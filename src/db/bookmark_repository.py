"""
Bookmark Repository

Database operations for bookmark management.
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
class Bookmark:
    """Bookmark model."""

    id: str
    profile_id: str
    name: str
    url: str
    folder: str | None
    position: int
    icon_url: str | None
    created_at: int
    updated_at: int


class BookmarkRepository:
    """Repository for bookmark database operations."""

    @staticmethod
    async def create(
        profile_id: str,
        name: str,
        url: str,
        folder: str | None = None,
        position: int = 0,
        icon_url: str | None = None,
    ) -> Bookmark:
        """
        Create a new bookmark.

        Args:
            profile_id: UUID of the profile
            name: Bookmark display name
            url: Bookmark URL
            folder: Optional folder path
            position: Sort position
            icon_url: Optional favicon URL

        Returns:
            Created Bookmark object
        """
        async with get_db() as db:
            bookmark_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())

            await db.execute(
                """
                INSERT INTO bookmarks (id, profile_id, name, url, folder, position, icon_url, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (bookmark_id, profile_id, name, url, folder, position, icon_url, now, now),
            )
            await db.commit()

            logger.info(
                "bookmark_created",
                bookmark_id=bookmark_id,
                profile_id=profile_id,
                name=name,
            )

            return Bookmark(
                id=bookmark_id,
                profile_id=profile_id,
                name=name,
                url=url,
                folder=folder,
                position=position,
                icon_url=icon_url,
                created_at=now,
                updated_at=now,
            )

    @staticmethod
    async def get_by_id(bookmark_id: str) -> Bookmark | None:
        """Get a bookmark by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM bookmarks WHERE id = ?",
                (bookmark_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return Bookmark(
                id=row["id"],
                profile_id=row["profile_id"],
                name=row["name"],
                url=row["url"],
                folder=row["folder"],
                position=row["position"],
                icon_url=row["icon_url"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    @staticmethod
    async def get_by_profile(
        profile_id: str,
        folder: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Bookmark], int]:
        """
        Get bookmarks for a profile.

        Args:
            profile_id: UUID of the profile
            folder: Optional folder filter
            limit: Maximum items
            offset: Skip items

        Returns:
            Tuple of (bookmarks list, total count)
        """
        async with get_db() as db:
            # Build query
            where_clause = "WHERE profile_id = ?"
            params: list = [profile_id]

            if folder is not None:
                if folder == "":
                    where_clause += " AND (folder IS NULL OR folder = '')"
                else:
                    where_clause += " AND folder = ?"
                    params.append(folder)

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM bookmarks {where_clause}",
                params,
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get bookmarks
            cursor = await db.execute(
                f"""
                SELECT * FROM bookmarks
                {where_clause}
                ORDER BY folder, position, name
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            )
            rows = await cursor.fetchall()

            bookmarks = [
                Bookmark(
                    id=row["id"],
                    profile_id=row["profile_id"],
                    name=row["name"],
                    url=row["url"],
                    folder=row["folder"],
                    position=row["position"],
                    icon_url=row["icon_url"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"],
                )
                for row in rows
            ]

            return bookmarks, total

    @staticmethod
    async def update(
        bookmark_id: str,
        name: str | None = None,
        url: str | None = None,
        folder: str | None = None,
        position: int | None = None,
        icon_url: str | None = None,
    ) -> Bookmark | None:
        """Update a bookmark."""
        async with get_db() as db:
            # Build update query
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if url is not None:
                updates.append("url = ?")
                params.append(url)
            if folder is not None:
                updates.append("folder = ?")
                params.append(folder if folder else None)
            if position is not None:
                updates.append("position = ?")
                params.append(position)
            if icon_url is not None:
                updates.append("icon_url = ?")
                params.append(icon_url if icon_url else None)

            if not updates:
                return await BookmarkRepository.get_by_id(bookmark_id)

            updates.append("updated_at = ?")
            params.append(int(datetime.utcnow().timestamp()))

            params.append(bookmark_id)

            await db.execute(
                f"UPDATE bookmarks SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("bookmark_updated", bookmark_id=bookmark_id)

        return await BookmarkRepository.get_by_id(bookmark_id)

    @staticmethod
    async def delete(bookmark_id: str) -> bool:
        """Delete a bookmark."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM bookmarks WHERE id = ?",
                (bookmark_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("bookmark_deleted", bookmark_id=bookmark_id)

            return deleted

    @staticmethod
    async def delete_by_profile(profile_id: str) -> int:
        """Delete all bookmarks for a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM bookmarks WHERE profile_id = ?",
                (profile_id,),
            )
            await db.commit()

            logger.info(
                "profile_bookmarks_deleted",
                profile_id=profile_id,
                count=cursor.rowcount,
            )

            return cursor.rowcount

    @staticmethod
    async def bulk_create(
        profile_id: str,
        bookmarks: list[dict[str, Any]],
    ) -> list[Bookmark]:
        """
        Bulk create bookmarks.

        Args:
            profile_id: UUID of the profile
            bookmarks: List of bookmark dicts with name, url, folder, position

        Returns:
            List of created Bookmark objects
        """
        async with get_db() as db:
            created = []
            now = int(datetime.utcnow().timestamp())

            for i, bm in enumerate(bookmarks):
                bookmark_id = str(uuid.uuid4())

                await db.execute(
                    """
                    INSERT INTO bookmarks (id, profile_id, name, url, folder, position, icon_url, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        bookmark_id,
                        profile_id,
                        bm.get("name", f"Bookmark {i+1}"),
                        bm.get("url", ""),
                        bm.get("folder"),
                        bm.get("position", i),
                        bm.get("icon_url"),
                        now,
                        now,
                    ),
                )

                created.append(
                    Bookmark(
                        id=bookmark_id,
                        profile_id=profile_id,
                        name=bm.get("name", f"Bookmark {i+1}"),
                        url=bm.get("url", ""),
                        folder=bm.get("folder"),
                        position=bm.get("position", i),
                        icon_url=bm.get("icon_url"),
                        created_at=now,
                        updated_at=now,
                    )
                )

            await db.commit()

            logger.info(
                "bookmarks_bulk_created",
                profile_id=profile_id,
                count=len(created),
            )

            return created

    @staticmethod
    async def get_folders(profile_id: str) -> list[str]:
        """Get all unique folder names for a profile."""
        async with get_db() as db:
            cursor = await db.execute(
                """
                SELECT DISTINCT folder FROM bookmarks
                WHERE profile_id = ? AND folder IS NOT NULL AND folder != ''
                ORDER BY folder
                """,
                (profile_id,),
            )
            rows = await cursor.fetchall()

            return [row["folder"] for row in rows]
