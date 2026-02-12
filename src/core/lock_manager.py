"""
Profile Lock Manager

File-based locking for profile sessions to prevent concurrent access.
Uses portalocker for cross-platform file locking.
"""

import json
import os
import time
from pathlib import Path
from typing import Any

import portalocker
import structlog

from src.db.models import current_timestamp

logger = structlog.get_logger(__name__)

# Lock file timeout in seconds
LOCK_TIMEOUT = 5
# Stale lock threshold in seconds (1 hour)
STALE_LOCK_THRESHOLD = 3600


class LockError(Exception):
    """Base exception for lock-related errors."""

    pass


class ProfileLockedError(LockError):
    """Raised when a profile is already locked."""

    def __init__(self, profile_id: str, lock_info: dict[str, Any] | None = None):
        self.profile_id = profile_id
        self.lock_info = lock_info
        message = f"Profile {profile_id} is already locked"
        if lock_info:
            message += f" by PID {lock_info.get('pid')} since {lock_info.get('locked_at')}"
        super().__init__(message)


class LockManager:
    """
    Manages file-based locks for browser profiles.

    Each profile has a .lock file in its user_data_dir containing:
    - pid: Process ID that holds the lock
    - locked_at: Unix timestamp when lock was acquired
    - run_id: Run instance ID
    """

    @staticmethod
    def get_lock_path(user_data_dir: str) -> Path:
        """Get the lock file path for a profile."""
        return Path(user_data_dir) / ".lock"

    @staticmethod
    def acquire_lock(
        user_data_dir: str,
        run_id: str,
        pid: int | None = None,
    ) -> bool:
        """
        Acquire a lock for a profile.

        Args:
            user_data_dir: Profile's user data directory
            run_id: Run instance ID
            pid: Process ID (defaults to current process)

        Returns:
            True if lock acquired successfully

        Raises:
            ProfileLockedError: If profile is already locked
        """
        lock_path = LockManager.get_lock_path(user_data_dir)
        pid = pid or os.getpid()

        # Ensure directory exists
        lock_path.parent.mkdir(parents=True, exist_ok=True)

        # Check for existing lock
        existing_lock = LockManager.read_lock(user_data_dir)
        if existing_lock and not LockManager.is_stale(existing_lock):
            raise ProfileLockedError(user_data_dir, existing_lock)

        # Write lock file
        lock_info = {
            "pid": pid,
            "locked_at": current_timestamp(),
            "run_id": run_id,
        }

        try:
            with portalocker.Lock(
                str(lock_path),
                mode="w",
                timeout=LOCK_TIMEOUT,
                flags=portalocker.LOCK_EX | portalocker.LOCK_NB,
            ) as f:
                json.dump(lock_info, f)
                f.flush()

            logger.info(
                "lock_acquired",
                user_data_dir=user_data_dir,
                run_id=run_id,
                pid=pid,
            )
            return True

        except portalocker.LockException as e:
            logger.warning(
                "lock_acquisition_failed",
                user_data_dir=user_data_dir,
                error=str(e),
            )
            raise ProfileLockedError(user_data_dir, existing_lock) from e

    @staticmethod
    def release_lock(user_data_dir: str, run_id: str | None = None) -> bool:
        """
        Release a lock for a profile.

        Args:
            user_data_dir: Profile's user data directory
            run_id: Optional run_id to verify ownership

        Returns:
            True if lock released, False if no lock existed
        """
        lock_path = LockManager.get_lock_path(user_data_dir)

        if not lock_path.exists():
            return False

        # Verify ownership if run_id provided
        if run_id:
            existing_lock = LockManager.read_lock(user_data_dir)
            if existing_lock and existing_lock.get("run_id") != run_id:
                logger.warning(
                    "lock_release_denied",
                    user_data_dir=user_data_dir,
                    requested_run_id=run_id,
                    actual_run_id=existing_lock.get("run_id"),
                )
                return False

        try:
            lock_path.unlink()
            logger.info("lock_released", user_data_dir=user_data_dir, run_id=run_id)
            return True
        except OSError as e:
            logger.error(
                "lock_release_failed",
                user_data_dir=user_data_dir,
                error=str(e),
            )
            return False

    @staticmethod
    def is_locked(user_data_dir: str) -> bool:
        """
        Check if a profile is currently locked.

        Args:
            user_data_dir: Profile's user data directory

        Returns:
            True if locked (and lock is not stale), False otherwise
        """
        lock_info = LockManager.read_lock(user_data_dir)
        if not lock_info:
            return False

        return not LockManager.is_stale(lock_info)

    @staticmethod
    def read_lock(user_data_dir: str) -> dict[str, Any] | None:
        """
        Read lock file contents.

        Args:
            user_data_dir: Profile's user data directory

        Returns:
            Lock info dict or None if no lock exists
        """
        lock_path = LockManager.get_lock_path(user_data_dir)

        if not lock_path.exists():
            return None

        try:
            with open(lock_path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    @staticmethod
    def is_stale(lock_info: dict[str, Any]) -> bool:
        """
        Check if a lock is stale (old enough to be considered abandoned).

        Args:
            lock_info: Lock information dict

        Returns:
            True if lock is stale, False otherwise
        """
        locked_at = lock_info.get("locked_at", 0)
        now = current_timestamp()

        if now - locked_at > STALE_LOCK_THRESHOLD:
            # Also check if the PID is still alive
            pid = lock_info.get("pid")
            if pid and not LockManager.is_process_alive(pid):
                return True
            # Even if process check fails, consider stale if very old
            if now - locked_at > STALE_LOCK_THRESHOLD * 2:
                return True

        return False

    @staticmethod
    def is_process_alive(pid: int) -> bool:
        """
        Check if a process with the given PID is still running.

        Args:
            pid: Process ID

        Returns:
            True if process is alive, False otherwise
        """
        try:
            # On Windows and Unix, this sends signal 0 which checks existence
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False

    @staticmethod
    def recover_stale_lock(user_data_dir: str) -> bool:
        """
        Recover a stale lock by removing it.

        Args:
            user_data_dir: Profile's user data directory

        Returns:
            True if stale lock was recovered, False if lock was valid or didn't exist
        """
        lock_info = LockManager.read_lock(user_data_dir)

        if not lock_info:
            return False

        if not LockManager.is_stale(lock_info):
            return False

        lock_path = LockManager.get_lock_path(user_data_dir)

        try:
            lock_path.unlink()
            logger.info(
                "stale_lock_recovered",
                user_data_dir=user_data_dir,
                stale_lock_info=lock_info,
            )
            return True
        except OSError as e:
            logger.error(
                "stale_lock_recovery_failed",
                user_data_dir=user_data_dir,
                error=str(e),
            )
            return False

    @staticmethod
    def get_lock_info(user_data_dir: str) -> dict[str, Any] | None:
        """
        Get detailed lock information for a profile.

        Args:
            user_data_dir: Profile's user data directory

        Returns:
            Dict with lock info including is_stale flag, or None if not locked
        """
        lock_info = LockManager.read_lock(user_data_dir)

        if not lock_info:
            return None

        return {
            **lock_info,
            "is_stale": LockManager.is_stale(lock_info),
            "process_alive": LockManager.is_process_alive(lock_info.get("pid", 0)),
        }
