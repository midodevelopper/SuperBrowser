"""
Extension Pack Repository

Database operations for extension pack management.
M2 milestone implementation.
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
class ExtensionPack:
    """Extension pack model."""

    id: str
    name: str
    description: str | None
    extensions: list[dict[str, Any]]  # List of extension configs
    enabled: bool
    created_at: int
    updated_at: int


@dataclass
class ProfileExtensionPack:
    """Profile-ExtensionPack association."""

    profile_id: str
    extension_pack_id: str
    enabled: bool
    created_at: int


class ExtensionPackRepository:
    """Repository for extension pack database operations."""

    @staticmethod
    async def create(
        name: str,
        description: str | None = None,
        extensions: list[dict[str, Any]] | None = None,
        enabled: bool = True,
    ) -> ExtensionPack:
        """
        Create a new extension pack.

        Args:
            name: Pack name (unique)
            description: Optional description
            extensions: List of extension configs
            enabled: Whether pack is enabled

        Returns:
            Created ExtensionPack object
        """
        async with get_db() as db:
            pack_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            extensions_json = json.dumps(extensions or [])

            await db.execute(
                """
                INSERT INTO extension_packs (id, name, description, extensions_json, enabled, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (pack_id, name, description, extensions_json, enabled, now, now),
            )
            await db.commit()

            logger.info(
                "extension_pack_created",
                pack_id=pack_id,
                name=name,
                extensions_count=len(extensions or []),
            )

            return ExtensionPack(
                id=pack_id,
                name=name,
                description=description,
                extensions=extensions or [],
                enabled=enabled,
                created_at=now,
                updated_at=now,
            )

    @staticmethod
    async def get_by_id(pack_id: str) -> ExtensionPack | None:
        """Get an extension pack by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM extension_packs WHERE id = ?",
                (pack_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return ExtensionPack(
                id=row["id"],
                name=row["name"],
                description=row["description"],
                extensions=json.loads(row["extensions_json"]),
                enabled=bool(row["enabled"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    @staticmethod
    async def get_by_name(name: str) -> ExtensionPack | None:
        """Get an extension pack by name."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM extension_packs WHERE name = ?",
                (name,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return ExtensionPack(
                id=row["id"],
                name=row["name"],
                description=row["description"],
                extensions=json.loads(row["extensions_json"]),
                enabled=bool(row["enabled"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        enabled_only: bool = False,
    ) -> tuple[list[ExtensionPack], int]:
        """
        Get all extension packs.

        Args:
            limit: Maximum items
            offset: Skip items
            enabled_only: Only return enabled packs

        Returns:
            Tuple of (packs list, total count)
        """
        async with get_db() as db:
            where_clause = "WHERE enabled = 1" if enabled_only else ""

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM extension_packs {where_clause}",
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get packs
            cursor = await db.execute(
                f"""
                SELECT * FROM extension_packs
                {where_clause}
                ORDER BY name
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            )
            rows = await cursor.fetchall()

            packs = [
                ExtensionPack(
                    id=row["id"],
                    name=row["name"],
                    description=row["description"],
                    extensions=json.loads(row["extensions_json"]),
                    enabled=bool(row["enabled"]),
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]

            return packs, total

    @staticmethod
    async def update(
        pack_id: str,
        name: str | None = None,
        description: str | None = None,
        extensions: list[dict[str, Any]] | None = None,
        enabled: bool | None = None,
    ) -> ExtensionPack | None:
        """Update an extension pack."""
        async with get_db() as db:
            # Build update query
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            if extensions is not None:
                updates.append("extensions_json = ?")
                params.append(json.dumps(extensions))
            if enabled is not None:
                updates.append("enabled = ?")
                params.append(enabled)

            if not updates:
                return await ExtensionPackRepository.get_by_id(pack_id)

            updates.append("updated_at = ?")
            params.append(int(datetime.utcnow().timestamp()))

            params.append(pack_id)

            await db.execute(
                f"UPDATE extension_packs SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("extension_pack_updated", pack_id=pack_id)

        return await ExtensionPackRepository.get_by_id(pack_id)

    @staticmethod
    async def delete(pack_id: str) -> bool:
        """Delete an extension pack."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM extension_packs WHERE id = ?",
                (pack_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("extension_pack_deleted", pack_id=pack_id)

            return deleted

    # Profile-Extension Pack associations

    @staticmethod
    async def attach_to_profile(
        profile_id: str,
        pack_id: str,
        enabled: bool = True,
    ) -> bool:
        """
        Attach an extension pack to a profile.

        Args:
            profile_id: Profile UUID
            pack_id: Extension pack UUID
            enabled: Whether the pack is enabled for this profile

        Returns:
            True if attached successfully
        """
        async with get_db() as db:
            now = int(datetime.utcnow().timestamp())

            try:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO profile_extension_packs (profile_id, extension_pack_id, enabled, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (profile_id, pack_id, enabled, now),
                )
                await db.commit()

                logger.info(
                    "extension_pack_attached",
                    profile_id=profile_id,
                    pack_id=pack_id,
                )

                return True
            except Exception as e:
                logger.error(
                    "extension_pack_attach_failed",
                    profile_id=profile_id,
                    pack_id=pack_id,
                    error=str(e),
                )
                return False

    @staticmethod
    async def detach_from_profile(profile_id: str, pack_id: str) -> bool:
        """Detach an extension pack from a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                """
                DELETE FROM profile_extension_packs
                WHERE profile_id = ? AND extension_pack_id = ?
                """,
                (profile_id, pack_id),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info(
                    "extension_pack_detached",
                    profile_id=profile_id,
                    pack_id=pack_id,
                )

            return deleted

    @staticmethod
    async def get_profile_packs(
        profile_id: str,
        enabled_only: bool = True,
    ) -> list[ExtensionPack]:
        """
        Get all extension packs for a profile.

        Args:
            profile_id: Profile UUID
            enabled_only: Only return enabled packs

        Returns:
            List of ExtensionPack objects
        """
        async with get_db() as db:
            where_clause = """
                WHERE pep.profile_id = ?
                AND ep.enabled = 1
            """
            if enabled_only:
                where_clause += " AND pep.enabled = 1"

            cursor = await db.execute(
                f"""
                SELECT ep.* FROM extension_packs ep
                JOIN profile_extension_packs pep ON ep.id = pep.extension_pack_id
                {where_clause}
                ORDER BY ep.name
                """,
                (profile_id,),
            )
            rows = await cursor.fetchall()

            return [
                ExtensionPack(
                    id=row["id"],
                    name=row["name"],
                    description=row["description"],
                    extensions=json.loads(row["extensions_json"]),
                    enabled=bool(row["enabled"]),
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]

    @staticmethod
    async def get_profile_extensions(
        profile_id: str,
        enabled_only: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Get all extensions for a profile (flattened from all packs).

        Args:
            profile_id: Profile UUID
            enabled_only: Only return from enabled packs

        Returns:
            List of extension config dicts
        """
        packs = await ExtensionPackRepository.get_profile_packs(
            profile_id, enabled_only
        )

        extensions = []
        for pack in packs:
            extensions.extend(pack.extensions)

        return extensions
