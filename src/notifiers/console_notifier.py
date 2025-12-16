"""
Console notifier implementation for development and testing.

This notifier outputs alerts to the console/terminal, making it useful
for development, testing, and standalone monitoring scenarios.
"""

import asyncio
from typing import Dict, Any
from ..models import ImbalanceResult
from .base import BaseNotifier


class ConsoleNotifier(BaseNotifier):
    """Console/terminal notifier for displaying alerts in the terminal."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize the console notifier.
        
        Args:
            config: Configuration dictionary with optional settings:
                   - 'colored_output': Enable colored terminal output (default: True)
                   - 'show_details': Show detailed information (default: True)
                   - 'prefix': Custom prefix for alert messages (default: "🚨")
        """
        super().__init__(config)
        self.colored_output = self.config.get('colored_output', True)
        self.show_details = self.config.get('show_details', True)
        self.prefix = self.config.get('prefix', '🚨')
    
    async def send_alert(self, result: ImbalanceResult, threshold: float) -> bool:
        """
        Send alert to console output.
        
        Args:
            result: The imbalance calculation result
            threshold: The threshold that was exceeded
            
        Returns:
            bool: Always True (console output doesn't fail)
        """
        try:
            message = self._format_console_message(result, threshold)
            print(message)
            return True
        except Exception as e:
            print(f"Error formatting console alert: {e}")
            return False
    
    async def test_connection(self) -> bool:
        """
        Test console output capability.
        
        Returns:
            bool: Always True (console is always available)
        """
        try:
            print(f"✓ ConsoleNotifier test - Output working correctly")
            return True
        except Exception:
            return False
    
    def _format_console_message(self, result: ImbalanceResult, threshold: float) -> str:
        """
        Format alert message for console display with optional colors and details.
        
        Args:
            result: The imbalance calculation result
            threshold: The threshold that was exceeded
            
        Returns:
            str: Formatted console message
        """
        # Determine colors and indicators
        if self.colored_output:
            # ANSI color codes
            RED = '\033[91m'
            GREEN = '\033[92m'
            YELLOW = '\033[93m'
            BLUE = '\033[94m'
            BOLD = '\033[1m'
            RESET = '\033[0m'
        else:
            RED = GREEN = YELLOW = BLUE = BOLD = RESET = ''
        
        # Determine direction and color
        if result.ratio > 0:
            direction = "BUYING"
            ratio_color = GREEN
            arrow = "📈"
        else:
            direction = "SELLING"
            ratio_color = RED
            arrow = "📉"
        
        # Build message
        header = f"{BOLD}{self.prefix} IMBALANCE ALERT {RESET}"
        
        if self.show_details:
            # Detailed format
            message = (
                f"\n{header}\n"
                f"{'='*50}\n"
                f"{BLUE}Symbol:{RESET} {BOLD}{result.symbol}{RESET}\n"
                f"{ratio_color}Ratio:{RESET} {BOLD}{result.ratio:+.4f}{RESET} (threshold: {threshold:.3f})\n"
                f"{YELLOW}Direction:{RESET} {arrow} {BOLD}{direction}{RESET} pressure detected\n"
                f"{BLUE}Bid Volume:{RESET} {result.bid_volume:,.2f}\n"
                f"{BLUE}Ask Volume:{RESET} {result.ask_volume:,.2f}\n"
                f"{BLUE}Time:{RESET} {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{'='*50}"
            )
        else:
            # Compact format
            message = (
                f"{header} {BOLD}{result.symbol}{RESET} - "
                f"Ratio: {ratio_color}{result.ratio:+.4f}{RESET} "
                f"({arrow} {direction}) - "
                f"{result.timestamp.strftime('%H:%M:%S')}"
            )
        
        return message
    
    def set_colored_output(self, enabled: bool) -> None:
        """
        Enable or disable colored terminal output.
        
        Args:
            enabled: Whether to use colored output
        """
        self.colored_output = enabled
        self.config['colored_output'] = enabled
    
    def set_show_details(self, enabled: bool) -> None:
        """
        Enable or disable detailed alert information.
        
        Args:
            enabled: Whether to show detailed information
        """
        self.show_details = enabled
        self.config['show_details'] = enabled