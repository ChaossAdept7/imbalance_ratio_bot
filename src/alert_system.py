"""
Alert system for managing and routing imbalance notifications.

This module provides the central AlertSystem class that manages multiple
notification channels and handles alert distribution based on configuration.
"""

import asyncio
import logging
import tomllib
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from .models import ImbalanceResult
from .notifiers.base import BaseNotifier
from .notifiers.console_notifier import ConsoleNotifier
from .notifiers.telegram_notifier import TelegramNotifier

# Configure logging
logger = logging.getLogger(__name__)


class AlertSystem:
    """Central alert management system for routing notifications to multiple channels."""
    
    def __init__(self, threshold: Optional[float] = None, cooldown_minutes: Optional[float] = None, 
                 max_retries: Optional[int] = None, retry_delay: Optional[float] = None):
        """
        Initialize the alert system.
        
        Args:
            threshold: Alert threshold for triggering alerts (defaults to config or 0.1)
            cooldown_minutes: Cooldown period in minutes (defaults to config or 1.0)
            max_retries: Maximum retry attempts (defaults to config or 3)
            retry_delay: Retry delay in seconds (defaults to config or 1.0)
        """
        # Load configuration from file if parameters not provided
        config = self._load_config()
        
        self.threshold = threshold if threshold is not None else config.get('threshold', 0.1)
        self.cooldown_period = timedelta(
            minutes=cooldown_minutes if cooldown_minutes is not None else config.get('cooldown_minutes', 1.0)
        )
        self.max_retries = max_retries if max_retries is not None else config.get('max_retries', 3)
        self.retry_delay = retry_delay if retry_delay is not None else config.get('retry_delay', 1.0)
        
        self.notifiers: List[BaseNotifier] = []
        self.alert_history: Dict[str, datetime] = {}
        self.is_running = False
        
        # Auto-initialize notifiers from configuration
        self._config = config
        self._initialize_notifiers()
        
        logger.info(f"AlertSystem initialized with threshold: {self.threshold}, "
                   f"cooldown: {self.cooldown_period.total_seconds()/60:.1f}min, "
                   f"max_retries: {self.max_retries}, retry_delay: {self.retry_delay}s")
    
    def _initialize_notifiers(self) -> None:
        """Initialize and register notifiers based on configuration."""
        # Always register console notifier for development and logging
        console_notifier = ConsoleNotifier()
        self.register_notifier(console_notifier)
        
        # Initialize telegram notifier - it will read configuration from environment variables
        try:
            telegram_notifier = TelegramNotifier()
            self.register_notifier(telegram_notifier)
            logger.info("Telegram notifier initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Telegram notifier: {e}")
            logger.warning("Telegram notifications disabled - check environment variables TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_IDS")
    
    @staticmethod
    def _load_config() -> Dict[str, Any]:
        """
        Load configuration from config.toml file.
        
        Returns:
            Dict containing configuration values
        """
        # Look for config.toml in the project root (parent directory of src)
        config_path = Path(__file__).parent.parent / "config.toml"
        if not config_path.exists():
            # Fallback to current directory for backward compatibility
            config_path = Path("config.toml")
            if not config_path.exists():
                logger.warning("config.toml not found, using default values")
                return {}
        
        try:
            with open(config_path, "rb") as f:
                toml_config = tomllib.load(f)
            
            # Extract alert system configuration
            monitor_config = toml_config.get("monitor", {})
            alerts_config = toml_config.get("alerts", {})
            
            config = {
                'threshold': monitor_config.get('imbalance_threshold', 0.1),
                'cooldown_minutes': alerts_config.get('cooldown_minutes', 1.0),
                'max_retries': alerts_config.get('max_retries', 3),
                'retry_delay': alerts_config.get('retry_delay', 1.0)
            }
            
            logger.info(f"Loaded configuration from config.toml: {config}")
            return config
            
        except Exception as e:
            logger.error(f"Failed to load config.toml: {e}")
            return {}
    
    @classmethod
    def from_config(cls, config_path: str = "config.toml") -> "AlertSystem":
        """
        Create AlertSystem instance from configuration file.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            AlertSystem instance configured from file
        """
        return cls()  # Will automatically load from config.toml
    
    def register_notifier(self, notifier: BaseNotifier) -> None:
        """
        Register a notifier implementation.
        
        Args:
            notifier: A BaseNotifier implementation to add to the system
        """
        if not isinstance(notifier, BaseNotifier):
            raise TypeError("Notifier must be an instance of BaseNotifier")
        
        self.notifiers.append(notifier)
        logger.info(f"Registered notifier: {notifier.__class__.__name__}")
    
    def set_threshold(self, threshold: float) -> None:
        """
        Update the alert threshold.
        
        Args:
            threshold: New threshold value (0.0 to 1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Threshold must be between 0.0 and 1.0")
        
        old_threshold = self.threshold
        self.threshold = threshold
        logger.info(f"Alert threshold changed from {old_threshold} to {threshold}")
    
    def should_send_alert(self, result: ImbalanceResult) -> bool:
        """
        Check if an alert should be sent based on threshold and cooldown.
        
        Args:
            result: The imbalance calculation result to check
            
        Returns:
            bool: True if an alert should be sent
        """
        # Check threshold
        if abs(result.ratio) <= self.threshold:
            return False
        
        # Check cooldown period to prevent spam
        now = datetime.now()
        last_alert_key = f"{result.symbol}:{result.ratio > 0}"  # Include direction
        
        if last_alert_key in self.alert_history:
            time_since_last = now - self.alert_history[last_alert_key]
            if time_since_last < self.cooldown_period:
                logger.debug(f"Alert for {result.symbol} still in cooldown period")
                return False
        
        return True
    
    async def send_alert(self, result: ImbalanceResult) -> Dict[str, bool]:
        """
        Send alert to all registered and enabled notifiers.
        
        Args:
            result: The imbalance calculation result that triggered the alert
            
        Returns:
            Dict[str, bool]: Dictionary mapping notifier class names to success status
        """
        if not self.should_send_alert(result):
            return {}
        
        # Update alert history
        now = datetime.now()
        alert_key = f"{result.symbol}:{result.ratio > 0}"
        self.alert_history[alert_key] = now
        
        # Clean up old history entries (older than 1 hour)
        cutoff_time = now - timedelta(hours=1)
        self.alert_history = {
            key: timestamp for key, timestamp in self.alert_history.items()
            if timestamp > cutoff_time
        }
        
        # Send alerts to all notifiers
        results = {}
        send_tasks = []
        
        for notifier in self.notifiers:
            if notifier.is_enabled:
                task = asyncio.create_task(
                    notifier.send_with_retry(result, self.threshold),
                    name=f"alert_{notifier.__class__.__name__}"
                )
                send_tasks.append((notifier.__class__.__name__, task))
        
        # Wait for all notifications to complete
        for notifier_name, task in send_tasks:
            try:
                success = await task
                results[notifier_name] = success
                if success:
                    logger.info(f"Alert sent successfully via {notifier_name}")
                else:
                    logger.warning(f"Failed to send alert via {notifier_name}")
            except Exception as e:
                logger.error(f"Error sending alert via {notifier_name}: {e}")
                results[notifier_name] = False
        
        return results
    
    async def test_all_notifiers(self) -> Dict[str, bool]:
        """
        Test all registered notifiers.
        
        Returns:
            Dict[str, bool]: Dictionary mapping notifier class names to test results
        """
        results = {}
        
        for notifier in self.notifiers:
            try:
                success = await notifier.test_connection()
                results[notifier.__class__.__name__] = success
                status = "✓ PASS" if success else "✗ FAIL"
                logger.info(f"Notifier test {notifier.__class__.__name__}: {status}")
            except Exception as e:
                logger.error(f"Error testing {notifier.__class__.__name__}: {e}")
                results[notifier.__class__.__name__] = False
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the alert system.
        
        Returns:
            Dict containing system statistics
        """
        enabled_count = sum(1 for notifier in self.notifiers if notifier.is_enabled)
        
        return {
            'threshold': self.threshold,
            'total_notifiers': len(self.notifiers),
            'enabled_notifiers': enabled_count,
            'disabled_notifiers': len(self.notifiers) - enabled_count,
            'recent_alerts': len(self.alert_history),
            'cooldown_period_minutes': self.cooldown_period.total_seconds() / 60,
            'notifier_types': [notifier.__class__.__name__ for notifier in self.notifiers]
        }
    
    async def process_imbalance_result(self, result: ImbalanceResult) -> Optional[Dict[str, bool]]:
        """
        Process an imbalance result and send alerts if necessary.
        
        This is the main entry point for the alert system.
        
        Args:
            result: The imbalance calculation result to process
            
        Returns:
            Optional[Dict[str, bool]]: Alert sending results if alerts were sent, None otherwise
        """
        try:
            if self.should_send_alert(result):
                logger.info(f"Threshold exceeded for {result.symbol}: {result.ratio:+.4f} > {self.threshold}")
                return await self.send_alert(result)
            else:
                logger.debug(f"No alert needed for {result.symbol}: {result.ratio:+.4f}")
                return None
        except Exception as e:
            logger.error(f"Error processing imbalance result: {e}")
            return None