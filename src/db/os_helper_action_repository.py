"""
OS Helper Action Repository

Database operations for tracking OS-level modifications and rollback state.
M4 milestone implementation.
"""

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import structlog

from src.db.repository import get_db

logger = structlog.get_logger(__name__)


# Action types
ACTION_TYPE_MAC_CHANGE = "mac_change"
ACTION_TYPE_DEVICE_NAME = "device_name"
ACTION_TYPE_FIREWALL_RULE = "firewall_rule"

# Action statuses
STATUS_PENDING = "pending"
STATUS_APPLIED = "applied"
STATUS_ROLLED_BACK = "rolled_back"
STATUS_FAILED = "failed"


@dataclass
class OSHelperAction:
    """OS helper action tracking model."""

    id: str
    profile_id: str
    action_type: str
    params: dict[str, Any] | None
    original_value: str | None
    status: str
    created_at: int
    updated_at: int


class OSHelperActionRepository:
    """Repository for OS helper action database operations."""

    @staticmethod
    async def create(
        profile_id: str,
        action_type: str,
        params: dict[str, Any] | None = None,
        original_value: str | None = None,
        status: str = STATUS_PENDING,
    ) -> OSHelperAction:
        """
        Create a new OS helper action record.

        Args:
            profile_id: Associated profile ID
            action_type: Type of action (mac_change, device_name, firewall_rule)
            params: Action parameters
            original_value: Original value before modification (for rollback)
            status: Initial status

        Returns:
            Created OSHelperAction object

        Example params for mac_change:
            {
                "adapter_name": "Ethernet",
                "new_mac": "AA:BB:CC:DD:EE:FF"
            }

        Example params for firewall_rule:
            {
                "port_start": 10001,
                "port_end": 10010,
                "rule_names": ["SuperBrowser_In_10001", "SuperBrowser_Out_10001"]
            }
        """
        async with get_db() as db:
            action_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            params_json = json.dumps(params) if params else None

            await db.execute(
                """
                INSERT INTO os_helper_actions (id, profile_id, action_type, params_json, original_value, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (action_id, profile_id, action_type, params_json, original_value, status, now, now),
            )
            await db.commit()

            logger.info(
                "os_helper_action_created",
                action_id=action_id,
                profile_id=profile_id,
                action_type=action_type,
                status=status,
            )

            return OSHelperAction(
                id=action_id,
                profile_id=profile_id,
                action_type=action_type,
                params=params,
                original_value=original_value,
                status=status,
                created_at=now,
                updated_at=now,
            )

    @staticmethod
    async def get_by_id(action_id: str) -> OSHelperAction | None:
        """Get an OS helper action by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM os_helper_actions WHERE id = ?",
                (action_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return OSHelperAction(
                id=row["id"],
                profile_id=row["profile_id"],
                action_type=row["action_type"],
                params=json.loads(row["params_json"]) if row["params_json"] else None,
                original_value=row["original_value"],
                status=row["status"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    @staticmethod
    async def get_by_profile_id(
        profile_id: str,
        status_filter: str | None = None,
    ) -> list[OSHelperAction]:
        """
        Get all OS helper actions for a profile.

        Args:
            profile_id: Profile ID
            status_filter: Optional status filter (e.g., "applied" for pending rollback)

        Returns:
            List of OSHelperAction objects
        """
        async with get_db() as db:
            if status_filter:
                cursor = await db.execute(
                    "SELECT * FROM os_helper_actions WHERE profile_id = ? AND status = ? ORDER BY created_at ASC",
                    (profile_id, status_filter),
                )
            else:
                cursor = await db.execute(
                    "SELECT * FROM os_helper_actions WHERE profile_id = ? ORDER BY created_at ASC",
                    (profile_id,),
                )
            rows = await cursor.fetchall()

            return [
                OSHelperAction(
                    id=row["id"],
                    profile_id=row["profile_id"],
                    action_type=row["action_type"],
                    params=json.loads(row["params_json"]) if row["params_json"] else None,
                    original_value=row["original_value"],
                    status=row["status"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]

    @staticmethod
    async def get_pending_rollbacks(profile_id: str) -> list[OSHelperAction]:
        """
        Get all actions that need rollback for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            List of OSHelperAction objects with status "applied"
        """
        return await OSHelperActionRepository.get_by_profile_id(
            profile_id=profile_id,
            status_filter=STATUS_APPLIED,
        )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        status_filter: str | None = None,
        action_type_filter: str | None = None,
    ) -> tuple[list[OSHelperAction], int]:
        """
        Get all OS helper actions.

        Args:
            limit: Maximum items
            offset: Skip items
            status_filter: Filter by status
            action_type_filter: Filter by action type

        Returns:
            Tuple of (actions list, total count)
        """
        async with get_db() as db:
            # Build where clause
            where_clauses = []
            params: list = []

            if status_filter:
                where_clauses.append("status = ?")
                params.append(status_filter)
            if action_type_filter:
                where_clauses.append("action_type = ?")
                params.append(action_type_filter)

            where_sql = ""
            if where_clauses:
                where_sql = "WHERE " + " AND ".join(where_clauses)

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM os_helper_actions {where_sql}",
                params,
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get actions
            params.extend([limit, offset])
            cursor = await db.execute(
                f"""
                SELECT * FROM os_helper_actions
                {where_sql}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                params,
            )
            rows = await cursor.fetchall()

            actions = [
                OSHelperAction(
                    id=row["id"],
                    profile_id=row["profile_id"],
                    action_type=row["action_type"],
                    params=json.loads(row["params_json"]) if row["params_json"] else None,
                    original_value=row["original_value"],
                    status=row["status"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]

            return actions, total

    @staticmethod
    async def update_status(
        action_id: str,
        status: str,
    ) -> OSHelperAction | None:
        """
        Update the status of an action.

        Args:
            action_id: Action ID
            status: New status

        Returns:
            Updated OSHelperAction or None if not found
        """
        async with get_db() as db:
            now = int(datetime.utcnow().timestamp())
            cursor = await db.execute(
                "UPDATE os_helper_actions SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, action_id),
            )
            await db.commit()

            if cursor.rowcount == 0:
                return None

            logger.info(
                "os_helper_action_status_updated",
                action_id=action_id,
                status=status,
            )

        return await OSHelperActionRepository.get_by_id(action_id)

    @staticmethod
    async def mark_applied(
        action_id: str,
        original_value: str,
    ) -> OSHelperAction | None:
        """
        Mark an action as applied and store the original value for rollback.

        Args:
            action_id: Action ID
            original_value: Original value before modification

        Returns:
            Updated OSHelperAction or None if not found
        """
        async with get_db() as db:
            now = int(datetime.utcnow().timestamp())
            cursor = await db.execute(
                "UPDATE os_helper_actions SET status = ?, original_value = ?, updated_at = ? WHERE id = ?",
                (STATUS_APPLIED, original_value, now, action_id),
            )
            await db.commit()

            if cursor.rowcount == 0:
                return None

            logger.info(
                "os_helper_action_applied",
                action_id=action_id,
                original_value=original_value,
            )

        return await OSHelperActionRepository.get_by_id(action_id)

    @staticmethod
    async def mark_rolled_back(action_id: str) -> OSHelperAction | None:
        """Mark an action as rolled back."""
        return await OSHelperActionRepository.update_status(action_id, STATUS_ROLLED_BACK)

    @staticmethod
    async def mark_failed(action_id: str) -> OSHelperAction | None:
        """Mark an action as failed."""
        return await OSHelperActionRepository.update_status(action_id, STATUS_FAILED)

    @staticmethod
    async def delete(action_id: str) -> bool:
        """Delete an OS helper action."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM os_helper_actions WHERE id = ?",
                (action_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("os_helper_action_deleted", action_id=action_id)

            return deleted

    @staticmethod
    async def delete_by_profile_id(profile_id: str) -> int:
        """
        Delete all OS helper actions for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            Number of deleted actions
        """
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM os_helper_actions WHERE profile_id = ?",
                (profile_id,),
            )
            await db.commit()

            deleted_count = cursor.rowcount
            if deleted_count > 0:
                logger.info(
                    "os_helper_actions_deleted_for_profile",
                    profile_id=profile_id,
                    count=deleted_count,
                )

            return deleted_count

    @staticmethod
    async def cleanup_rolled_back(days_old: int = 7) -> int:
        """
        Clean up old rolled-back actions.

        Args:
            days_old: Delete actions older than this many days

        Returns:
            Number of deleted actions
        """
        async with get_db() as db:
            cutoff = int(datetime.utcnow().timestamp()) - (days_old * 24 * 60 * 60)
            cursor = await db.execute(
                "DELETE FROM os_helper_actions WHERE status = ? AND updated_at < ?",
                (STATUS_ROLLED_BACK, cutoff),
            )
            await db.commit()

            deleted_count = cursor.rowcount
            if deleted_count > 0:
                logger.info(
                    "os_helper_actions_cleanup",
                    count=deleted_count,
                    days_old=days_old,
                )

            return deleted_count
