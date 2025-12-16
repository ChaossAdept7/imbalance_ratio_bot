#!/usr/bin/env python3
"""
Real-Time Imbalance Monitor with Alert System

This script demonstrates the complete alert system working with live Binance data.
It streams real-time order book data and triggers alerts when imbalance thresholds are exceeded.

Usage:
    python real_time_monitor.py                        # Uses settings from config.toml
"""

import asyncio
import sys
import signal
import logging
import tomllib
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

from src.binance_client import BinanceClient
from src.imbalance_calculator import ImbalanceCalculator
from src.alert_system import AlertSystem
from src.notifiers.console_notifier import ConsoleNotifier
from src.models import TradingSymbol

# Configure logging to reduce noise
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)


class RealTimeMonitor:
    """Real-time monitoring system that integrates all components."""
    
    def __init__(self, symbols: List[str], max_duration: Optional[int] = None):
        """
        Initialize the real-time monitoring system.
        
        Args:
            symbols: List of trading symbols to monitor
            max_duration: Maximum duration in seconds (None for unlimited)
        """
        self.symbols = symbols
        self.max_duration = max_duration
        self.start_time = None
        self.is_running = False
        
        # Initialize components
        self.calculator = ImbalanceCalculator()
        self.alert_system = AlertSystem()  # Uses config.toml settings
        
        # Setup console notifier for alerts
        console_notifier = ConsoleNotifier({
            'colored_output': True,
            'show_details': True
        })
        self.alert_system.register_notifier(console_notifier)
        
        # Statistics
        self.processed_count = 0
        self.alert_count = 0
        self.symbol_stats = {symbol: {'count': 0, 'alerts': 0} for symbol in symbols}
    
    def print_header(self):
        """Print monitoring session header."""
        stats = self.alert_system.get_stats()
        
        print("=" * 80)
        print("🚨 REAL-TIME IMBALANCE ALERT MONITOR")
        print("=" * 80)
        print(f"Symbols: {', '.join(self.symbols)}")
        print(f"Alert Threshold: {stats['threshold']:.3f} (from config.toml)")
        print(f"Max Retries: {self.alert_system.max_retries}")
        if self.max_duration:
            print(f"Max Duration: {self.max_duration}s")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 80)
        print()
        print("📡 Connecting to Binance WebSocket...")
        print("⏳ Waiting for market imbalances to exceed threshold...")
        print("💡 Only alerts will be displayed (as per requirements)")
        print()
    
    def should_continue(self) -> bool:
        """Check if monitoring should continue based on time limit."""
        if not self.is_running:
            return False
            
        if self.max_duration and self.start_time:
            import time
            elapsed = time.time() - self.start_time
            if elapsed >= self.max_duration:
                return False
        
        return True
    
    def print_statistics(self):
        """Print session statistics."""
        if not self.start_time:
            return
        
        import time
        duration = time.time() - self.start_time
        
        print("\n" + "=" * 80)
        print("📊 MONITORING SESSION STATISTICS")
        print("=" * 80)
        print(f"Duration: {duration:.1f} seconds")
        print(f"Total Messages Processed: {self.processed_count}")
        print(f"Total Alerts Triggered: {self.alert_count}")
        if self.processed_count > 0:
            print(f"Alert Rate: {(self.alert_count/self.processed_count*100):.2f}%")
        print()
        
        print("Per Symbol Statistics:")
        for symbol, stats in self.symbol_stats.items():
            if stats['count'] > 0:
                alert_rate = (stats['alerts'] / stats['count'] * 100)
                print(f"  {symbol:<10}: {stats['count']:>4} messages, "
                      f"{stats['alerts']:>3} alerts ({alert_rate:>5.2f}%)")
            else:
                print(f"  {symbol:<10}: {stats['count']:>4} messages, "
                      f"{stats['alerts']:>3} alerts")
        print()
        
        # Show alert system stats
        alert_stats = self.alert_system.get_stats()
        print("Alert System Configuration:")
        print(f"  Threshold: {alert_stats['threshold']}")
        print(f"  Active Notifiers: {alert_stats['enabled_notifiers']}")
        print(f"  Recent Alert History: {alert_stats['recent_alerts']} entries")
        print()
    
    async def run(self):
        """Run the real-time monitoring session."""
        self.print_header()
        self.is_running = True
        
        import time
        self.start_time = time.time()
        
        try:
            # Test notifiers first
            print("🔧 Testing alert system...")
            test_results = await self.alert_system.test_all_notifiers()
            for notifier_name, success in test_results.items():
                status = "✓ READY" if success else "✗ FAILED"
                print(f"  {notifier_name}: {status}")
            print()
            
            # Start monitoring
            async with BinanceClient(self.symbols) as client:
                print("🔌 Connected to Binance WebSocket")
                print("📊 Processing real-time order book data...")
                print()
                
                async for order_book in client.stream_order_books():
                    if not self.should_continue():
                        print("\n⏱️  Time limit reached, stopping...")
                        break
                    
                    # Calculate imbalance from real data
                    result = self.calculator.calculate_imbalance(
                        symbol=order_book.symbol,
                        bids=order_book.bids,
                        asks=order_book.asks
                    )
                    
                    # Update statistics
                    self.processed_count += 1
                    self.symbol_stats[result.symbol]['count'] += 1
                    
                    # Process through alert system
                    alert_results = await self.alert_system.process_imbalance_result(result)
                    
                    # Update alert statistics
                    if alert_results:
                        self.alert_count += 1
                        self.symbol_stats[result.symbol]['alerts'] += 1
                        
                        # Print confirmation that alert was processed
                        notifier_count = len([r for r in alert_results.values() if r])
                        print(f"✅ Alert processed via {notifier_count} notifier(s)\n")
                    
                    # Brief pause to avoid overwhelming output
                    await asyncio.sleep(0.1)
        
        except KeyboardInterrupt:
            print("\n⏹️  Monitoring stopped by user (Ctrl+C)")
        except Exception as e:
            print(f"\n❌ Error during monitoring: {e}")
            logger.error(f"Monitoring error: {e}")
        
        finally:
            self.is_running = False
            self.print_statistics()


def setup_signal_handlers(monitor):
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        print(f"\n🛑 Received signal {signum}, shutting down gracefully...")
        monitor.is_running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def load_config() -> Dict[str, Any]:
    """
    Load configuration from config.toml file.
    
    Returns:
        Dict containing configuration values for monitoring
    """
    # Look for config.toml in the project root (parent directory of src)
    config_path = Path(__file__).parent.parent / "config.toml"
    if not config_path.exists():
        # Fallback to current directory for backward compatibility
        config_path = Path("config.toml")
        if not config_path.exists():
            logger.warning("config.toml not found, using default values")
            return {
                'symbols': ["BTCUSDT", "DOTUSDT", "SOLUSDT"],
                'max_duration': None
            }
    
    try:
        with open(config_path, "rb") as f:
            toml_config = tomllib.load(f)
        
        # Extract monitor configuration
        monitor_config = toml_config.get("monitor", {})
        
        # Get symbols and max_duration
        symbols = monitor_config.get('symbols', ["BTCUSDT", "DOTUSDT", "SOLUSDT"])
        max_duration = monitor_config.get('max_duration', 0)
        
        # Convert max_duration to None if it's 0 or negative (unlimited)
        if max_duration <= 0:
            max_duration = None
        
        config = {
            'symbols': symbols,
            'max_duration': max_duration
        }
        
        logger.info(f"Loaded monitor configuration: {config}")
        return config
        
    except Exception as e:
        logger.error(f"Failed to load config.toml: {e}")
        return {
            'symbols': ["BTCUSDT", "DOTUSDT", "SOLUSDT"],
            'max_duration': None
        }


async def main():
    """Main entry point for the real-time monitor."""
    config = load_config()
    
    # Validate and normalize symbols
    valid_symbols = []
    for symbol in config['symbols']:
        symbol = symbol.upper()
        if not symbol.endswith('USDT'):
            symbol += 'USDT'
        valid_symbols.append(symbol)
    
    # Create and setup monitor
    monitor = RealTimeMonitor(
        symbols=valid_symbols,
        max_duration=config['max_duration']
    )
    
    # Setup signal handlers for graceful shutdown
    setup_signal_handlers(monitor)
    
    # Run the monitor
    await monitor.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Failed to start real-time monitor: {e}")
        sys.exit(1)