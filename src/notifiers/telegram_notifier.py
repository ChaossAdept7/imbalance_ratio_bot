"""
Telegram notifier implementation using aiogram.

This notifier sends alerts to specified Telegram chats using a bot token.
It supports multiple chat IDs and provides rich formatting for imbalance alerts.
"""

import asyncio
from typing import Dict, Any, List, Optional
from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from ..models import ImbalanceResult
from .base import BaseNotifier


class TelegramNotifier(BaseNotifier):
    """Telegram bot notifier for sending imbalance alerts to Telegram chats."""

    def __init__(self):
        """Initialize Telegram notifier from environment variables."""
        super().__init__()

        from dotenv import load_dotenv
        import os

        load_dotenv()

        # Read required environment variables
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("Environment variable 'TELEGRAM_BOT_TOKEN' not found")

        chat_ids_str = os.getenv('TELEGRAM_CHAT_IDS')
        if not chat_ids_str:
            raise ValueError("Environment variable 'TELEGRAM_CHAT_IDS' not found")

        # Parse comma-separated chat IDs
        try:
            self.chat_ids = [int(chat_id.strip()) for chat_id in chat_ids_str.split(',')]
        except ValueError as e:
            raise ValueError(f"Invalid format in TELEGRAM_CHAT_IDS: {e}")

        # Set defaults
        self.parse_mode = 'HTML'
        self.disable_notification = False
        self.max_retries = 3
        self.retry_delay = 1.0

        # Initialize bot
        self.bot = Bot(token=self.token)
    
    async def send_alert(self, result: ImbalanceResult, threshold: float) -> bool:
        """
        Send alert to all configured Telegram chats.
        
        Args:
            result: The imbalance calculation result
            threshold: The threshold that was exceeded
            
        Returns:
            bool: True if alert was sent successfully to at least one chat
        """
        if not self.bot:
            return False
        
        message = self._format_telegram_message(result, threshold)
        success_count = 0
        
        for chat_id in self.chat_ids:
            try:
                await self.bot.send_message(
                    chat_id=chat_id,
                    text=message,
                    parse_mode=self.parse_mode,
                    disable_notification=self.disable_notification
                )
                success_count += 1
                
            except TelegramBadRequest as e:
                print(f"Failed to send alert to chat {chat_id}: {e}")
            except TelegramAPIError as e:
                print(f"Telegram API error for chat {chat_id}: {e}")
            except Exception as e:
                print(f"Unexpected error sending to chat {chat_id}: {e}")
        
        return success_count > 0

    async def test_connection(self) -> bool:
        """Test connection by sending a test message."""
        from ..models import ImbalanceResult
        from datetime import datetime

        # Create dummy result for testing
        test_result = ImbalanceResult(
            symbol="TEST",
            ratio=0.1,
            bid_volume=1000.0,
            ask_volume=900.0,
            timestamp=datetime.now()
        )
        return await self.send_alert(test_result, 0.05)
    
    def _format_telegram_message(self, result: ImbalanceResult, threshold: float) -> str:
        """
        Format alert message for Telegram with HTML markup.
        
        Args:
            result: The imbalance calculation result
            threshold: The threshold that was exceeded
            
        Returns:
            str: Formatted HTML message for Telegram
        """
        # Determine direction and emoji
        if result.ratio > 0:
            direction = "BUYING"
            direction_emoji = "📈"
            ratio_color = "🟢"
        else:
            direction = "SELLING"
            direction_emoji = "📉" 
            ratio_color = "🔴"
        
        # Format the message with HTML markup
        message = (
            f"🚨 <b>IMBALANCE ALERT</b> 🚨\n\n"
            f"<b>Symbol:</b> {result.symbol}\n"
            f"<b>Ratio:</b> {ratio_color} <code>{result.ratio:+.4f}</code>\n"
            f"<b>Threshold:</b> <code>{threshold:.3f}</code>\n"
            f"<b>Direction:</b> {direction_emoji} <b>{direction}</b> pressure\n\n"
            f"<b>Volume Details:</b>\n"
            f"• Bid Volume: <code>{result.bid_volume:,.2f}</code>\n"
            f"• Ask Volume: <code>{result.ask_volume:,.2f}</code>\n\n"
            f"<b>Time:</b> <code>{result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</code>"
        )
        
        return message
    
    async def close(self) -> None:
        """Close the bot session properly."""
        if self.bot:
            await self.bot.session.close()