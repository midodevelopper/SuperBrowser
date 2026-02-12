"""
TLS Profile Repository

Database operations for TLS/JA3 profile management.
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
class TLSProfile:
    """TLS/JA3 profile model."""

    id: str
    name: str
    ja3_config: dict[str, Any] | None
    description: str | None
    created_at: int


class TLSProfileRepository:
    """Repository for TLS profile database operations."""

    @staticmethod
    async def create(
        name: str,
        ja3_config: dict[str, Any] | None = None,
        description: str | None = None,
    ) -> TLSProfile:
        """
        Create a new TLS profile.

        Args:
            name: Profile name
            ja3_config: JA3 fingerprint configuration
            description: Optional description

        Returns:
            Created TLSProfile object
        """
        async with get_db() as db:
            profile_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            ja3_config_json = json.dumps(ja3_config) if ja3_config else None

            await db.execute(
                """
                INSERT INTO tls_profiles (id, name, ja3_config_json, description, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (profile_id, name, ja3_config_json, description, now),
            )
            await db.commit()

            logger.info(
                "tls_profile_created",
                profile_id=profile_id,
                name=name,
            )

            return TLSProfile(
                id=profile_id,
                name=name,
                ja3_config=ja3_config,
                description=description,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(profile_id: str) -> TLSProfile | None:
        """Get a TLS profile by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM tls_profiles WHERE id = ?",
                (profile_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return TLSProfile(
                id=row["id"],
                name=row["name"],
                ja3_config=json.loads(row["ja3_config_json"]) if row["ja3_config_json"] else None,
                description=row["description"],
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_by_name(name: str) -> TLSProfile | None:
        """Get a TLS profile by name."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM tls_profiles WHERE name = ?",
                (name,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return TLSProfile(
                id=row["id"],
                name=row["name"],
                ja3_config=json.loads(row["ja3_config_json"]) if row["ja3_config_json"] else None,
                description=row["description"],
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[TLSProfile], int]:
        """
        Get all TLS profiles.

        Args:
            limit: Maximum items
            offset: Skip items

        Returns:
            Tuple of (profiles list, total count)
        """
        async with get_db() as db:
            # Get total count
            cursor = await db.execute(
                "SELECT COUNT(*) as count FROM tls_profiles",
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get profiles
            cursor = await db.execute(
                """
                SELECT * FROM tls_profiles
                ORDER BY name
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            rows = await cursor.fetchall()

            profiles = [
                TLSProfile(
                    id=row["id"],
                    name=row["name"],
                    ja3_config=json.loads(row["ja3_config_json"]) if row["ja3_config_json"] else None,
                    description=row["description"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

            return profiles, total

    @staticmethod
    async def update(
        profile_id: str,
        name: str | None = None,
        ja3_config: dict[str, Any] | None = None,
        description: str | None = None,
    ) -> TLSProfile | None:
        """Update a TLS profile."""
        async with get_db() as db:
            # Build update query
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if ja3_config is not None:
                updates.append("ja3_config_json = ?")
                params.append(json.dumps(ja3_config))
            if description is not None:
                updates.append("description = ?")
                params.append(description)

            if not updates:
                return await TLSProfileRepository.get_by_id(profile_id)

            params.append(profile_id)

            await db.execute(
                f"UPDATE tls_profiles SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("tls_profile_updated", profile_id=profile_id)

        return await TLSProfileRepository.get_by_id(profile_id)

    @staticmethod
    async def delete(profile_id: str) -> bool:
        """Delete a TLS profile."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM tls_profiles WHERE id = ?",
                (profile_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("tls_profile_deleted", profile_id=profile_id)

            return deleted
