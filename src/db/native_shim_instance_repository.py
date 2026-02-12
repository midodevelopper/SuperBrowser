"""
NativeShim Instance Repository

Database operations for tracking NativeShim per-profile instances.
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


@dataclass
class NativeShimInstance:
    """NativeShim per-profile instance model."""

    id: str
    profile_id: str
    shim_port: int
    shim_pid: int | None
    config: dict[str, Any] | None
    created_at: int


class NativeShimInstanceRepository:
    """Repository for NativeShim instance database operations."""

    @staticmethod
    async def create(
        profile_id: str,
        shim_port: int,
        shim_pid: int | None = None,
        config: dict[str, Any] | None = None,
    ) -> NativeShimInstance:
        """
        Create a new NativeShim instance record.

        Args:
            profile_id: Associated profile ID
            shim_port: Port allocated for this profile's proxy
            shim_pid: Process ID of the shim (if applicable)
            config: Instance configuration including TLS profile, DNS resolver, etc.

        Returns:
            Created NativeShimInstance object

        Example config:
            {
                "tls_profile_id": "uuid",
                "dns_resolver_id": "uuid",
                "stun_config": {"rewrite_enabled": true}
            }
        """
        async with get_db() as db:
            instance_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            config_json = json.dumps(config) if config else None

            await db.execute(
                """
                INSERT INTO native_shim_instances (id, profile_id, shim_port, shim_pid, config_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (instance_id, profile_id, shim_port, shim_pid, config_json, now),
            )
            await db.commit()

            logger.info(
                "native_shim_instance_created",
                instance_id=instance_id,
                profile_id=profile_id,
                shim_port=shim_port,
            )

            return NativeShimInstance(
                id=instance_id,
                profile_id=profile_id,
                shim_port=shim_port,
                shim_pid=shim_pid,
                config=config,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(instance_id: str) -> NativeShimInstance | None:
        """Get a NativeShim instance by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM native_shim_instances WHERE id = ?",
                (instance_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return NativeShimInstance(
                id=row["id"],
                profile_id=row["profile_id"],
                shim_port=row["shim_port"],
                shim_pid=row["shim_pid"],
                config=json.loads(row["config_json"]) if row["config_json"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_by_profile_id(profile_id: str) -> NativeShimInstance | None:
        """Get the active NativeShim instance for a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM native_shim_instances WHERE profile_id = ? ORDER BY created_at DESC LIMIT 1",
                (profile_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return NativeShimInstance(
                id=row["id"],
                profile_id=row["profile_id"],
                shim_port=row["shim_port"],
                shim_pid=row["shim_pid"],
                config=json.loads(row["config_json"]) if row["config_json"] else None,
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[NativeShimInstance], int]:
        """
        Get all NativeShim instances.

        Args:
            limit: Maximum items
            offset: Skip items

        Returns:
            Tuple of (instances list, total count)
        """
        async with get_db() as db:
            # Get total count
            cursor = await db.execute(
                "SELECT COUNT(*) as count FROM native_shim_instances",
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get instances
            cursor = await db.execute(
                """
                SELECT * FROM native_shim_instances
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            rows = await cursor.fetchall()

            instances = [
                NativeShimInstance(
                    id=row["id"],
                    profile_id=row["profile_id"],
                    shim_port=row["shim_port"],
                    shim_pid=row["shim_pid"],
                    config=json.loads(row["config_json"]) if row["config_json"] else None,
                    created_at=row["created_at"],
                )
                for row in rows
            ]

            return instances, total

    @staticmethod
    async def get_active_ports() -> list[int]:
        """
        Get all currently allocated ports.

        Returns:
            List of allocated port numbers
        """
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT DISTINCT shim_port FROM native_shim_instances",
            )
            rows = await cursor.fetchall()
            return [row["shim_port"] for row in rows]

    @staticmethod
    async def update_pid(
        instance_id: str,
        shim_pid: int | None,
    ) -> NativeShimInstance | None:
        """Update the process ID for an instance."""
        async with get_db() as db:
            await db.execute(
                "UPDATE native_shim_instances SET shim_pid = ? WHERE id = ?",
                (shim_pid, instance_id),
            )
            await db.commit()

            logger.info(
                "native_shim_instance_pid_updated",
                instance_id=instance_id,
                shim_pid=shim_pid,
            )

        return await NativeShimInstanceRepository.get_by_id(instance_id)

    @staticmethod
    async def delete(instance_id: str) -> bool:
        """Delete a NativeShim instance."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM native_shim_instances WHERE id = ?",
                (instance_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("native_shim_instance_deleted", instance_id=instance_id)

            return deleted

    @staticmethod
    async def delete_by_profile_id(profile_id: str) -> int:
        """
        Delete all NativeShim instances for a profile.

        Args:
            profile_id: Profile ID

        Returns:
            Number of deleted instances
        """
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM native_shim_instances WHERE profile_id = ?",
                (profile_id,),
            )
            await db.commit()

            deleted_count = cursor.rowcount
            if deleted_count > 0:
                logger.info(
                    "native_shim_instances_deleted_for_profile",
                    profile_id=profile_id,
                    count=deleted_count,
                )

            return deleted_count
