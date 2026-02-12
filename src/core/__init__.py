"""
Core Module

Core functionality for Super Browser including:
- Profile locking
- Playwright browser management
- Session management
"""

from src.core.lock_manager import LockError, LockManager, ProfileLockedError
from src.core.playwright_manager import PlaywrightManager

__all__ = [
    "LockManager",
    "LockError",
    "ProfileLockedError",
    "PlaywrightManager",
]
