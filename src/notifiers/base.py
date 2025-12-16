"""
Abstract base class for notification implementations.

This module defines the interface that all notifier implementations must follow
to ensure consistency across different alert channels.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from ..models import ImbalanceResult


class BaseNotifier(ABC):
    """Abstract base class for all notification implementations."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the notifier with optional configuration.
        
        Args:
            config: Optional configuration dictionary specific to the notifier
        """
        self.config = config or {}
        self.is_enabled = True
        self.max_retries = self.config.get('max_retries', 3)
        self.retry_delay = self.config.get('retry_delay', 1.0)
    
    @abstractmethod
    async def send_alert(self, result: ImbalanceResult, threshold: float) -> bool:
        """
        Send an alert notification for an imbalance result.
        
        This method must be implemented by all notifier subclasses.
        
        Args:
            result: The imbalance calculation result that triggered the alert
            threshold: The threshold value that was exceeded
            
        Returns:
            bool: True if the alert was sent successfully, False otherwise
            
        Raises:
            NotImplementedError: If the subclass doesn't implement this method
        """
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """
        Test the connection/configuration for this notifier.
        
        Returns:
            bool: True if the notifier is properly configured and can send alerts
        """
        pass
    
    def enable(self) -> None:
        """Enable this notifier for sending alerts."""
        self.is_enabled = True
    
    def disable(self) -> None:
        """Disable this notifier from sending alerts."""
        self.is_enabled = False
    
    def format_alert_message(self, result: ImbalanceResult, threshold: float) -> str:
        """
        Format the alert message for display.
        
        This provides a default format that can be overridden by subclasses.
        
        Args:
            result: The imbalance calculation result
            threshold: The threshold that was exceeded
            
        Returns:
            str: Formatted alert message
        """
        direction = "BUYING" if result.ratio > 0 else "SELLING"
        return (
            f"🚨 IMBALANCE ALERT 🚨\n"
            f"Symbol: {result.symbol}\n"
            f"Ratio: {result.ratio:+.4f}\n"
            f"Threshold: {threshold:.3f}\n"
            f"Direction: {direction} pressure detected\n"
            f"Bid Volume: {result.bid_volume:.2f}\n"
            f"Ask Volume: {result.ask_volume:.2f}\n"
            f"Time: {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
        )
    
    async def send_with_retry(self, result: ImbalanceResult, threshold: float) -> bool:
        """
        Send alert with retry logic.
        
        Args:
            result: The imbalance calculation result
            threshold: The threshold that was exceeded
            
        Returns:
            bool: True if alert was sent successfully (with or without retries)
        """
        import asyncio
        
        if not self.is_enabled:
            return False
        
        for attempt in range(self.max_retries + 1):
            try:
                success = await self.send_alert(result, threshold)
                if success:
                    return True
                    
            except Exception as e:
                if attempt == self.max_retries:
                    # Last attempt failed, log error and return False
                    print(f"Failed to send alert via {self.__class__.__name__} after {self.max_retries} retries: {e}")
                    return False
                
                # Wait before retry
                await asyncio.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
        
        return False