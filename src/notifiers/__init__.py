"""
Notification system package for imbalance ratio alerts.

This package provides a modular notification system with pluggable
notifier implementations for different alert channels.
"""

from .base import BaseNotifier

__all__ = ['BaseNotifier']