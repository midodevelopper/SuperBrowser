"""
Synchronizer Repository

Database operations for multi-profile synchronization sessions.
"""

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

import structlog

from src.db.repository import get_db

logger = structlog.get_logger(__name__)


@dataclass
class SynchronizerSession:
    """Synchronizer session data model."""

    id: str
    name: str
    master_profile_id: str
    follower_profile_ids: list[str]
    mirror_mouse: bool
    mirror_keyboard: bool
    mirror_scroll: bool
    mirror_navigation: bool
    delay_variance_ms: int
    status: str  # inactive, active, paused
    last_active_at: int | None
    created_at: int


class SynchronizerRepository:
    """Repository for synchronizer session database operations."""

    @staticmethod
    async def create(
        name: str,
        master_profile_id: str,
        follower_profile_ids: list[str],
        mirror_mouse: bool = True,
        mirror_keyboard: bool = True,
        mirror_scroll: bool = True,
        mirror_navigation: bool = True,
        delay_variance_ms: int = 100,
    ) -> SynchronizerSession:
        """
        Create a new synchronizer session.

        Args:
            name: Session name
            master_profile_id: Profile ID that drives input
            follower_profile_ids: Profile IDs that mirror input
            mirror_mouse: Mirror mouse movements and clicks
            mirror_keyboard: Mirror keyboard input
            mirror_scroll: Mirror scroll events
            mirror_navigation: Mirror URL navigation
            delay_variance_ms: Random delay variance to apply

        Returns:
            Created session object
        """
        async with get_db() as db:
            session_id = str(uuid.uuid4())
            now = int(datetime.utcnow().timestamp())
            followers_json = json.dumps(follower_profile_ids)

            await db.execute(
                """
                INSERT INTO synchronizer_sessions (
                    id, name, master_profile_id, follower_profile_ids,
                    mirror_mouse, mirror_keyboard, mirror_scroll, mirror_navigation,
                    delay_variance_ms, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'inactive', ?)
                """,
                (
                    session_id, name, master_profile_id, followers_json,
                    mirror_mouse, mirror_keyboard, mirror_scroll, mirror_navigation,
                    delay_variance_ms, now
                ),
            )
            await db.commit()

            logger.info(
                "synchronizer_session_created",
                session_id=session_id,
                master=master_profile_id,
                followers=len(follower_profile_ids),
            )

            return SynchronizerSession(
                id=session_id,
                name=name,
                master_profile_id=master_profile_id,
                follower_profile_ids=follower_profile_ids,
                mirror_mouse=mirror_mouse,
                mirror_keyboard=mirror_keyboard,
                mirror_scroll=mirror_scroll,
                mirror_navigation=mirror_navigation,
                delay_variance_ms=delay_variance_ms,
                status="inactive",
                last_active_at=None,
                created_at=now,
            )

    @staticmethod
    async def get_by_id(session_id: str) -> SynchronizerSession | None:
        """Get a session by ID."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM synchronizer_sessions WHERE id = ?",
                (session_id,),
            )
            row = await cursor.fetchone()

            if not row:
                return None

            return SynchronizerSession(
                id=row["id"],
                name=row["name"],
                master_profile_id=row["master_profile_id"],
                follower_profile_ids=json.loads(row["follower_profile_ids"]),
                mirror_mouse=bool(row["mirror_mouse"]),
                mirror_keyboard=bool(row["mirror_keyboard"]),
                mirror_scroll=bool(row["mirror_scroll"]),
                mirror_navigation=bool(row["mirror_navigation"]),
                delay_variance_ms=row["delay_variance_ms"],
                status=row["status"],
                last_active_at=row["last_active_at"],
                created_at=row["created_at"],
            )

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        status: str | None = None,
    ) -> tuple[list[SynchronizerSession], int]:
        """
        Get all sessions with optional filtering.

        Args:
            limit: Maximum items
            offset: Skip items
            status: Filter by status (inactive, active, paused)

        Returns:
            Tuple of (sessions list, total count)
        """
        async with get_db() as db:
            conditions = []
            params: list = []

            if status:
                conditions.append("status = ?")
                params.append(status)

            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

            # Get total count
            cursor = await db.execute(
                f"SELECT COUNT(*) as count FROM synchronizer_sessions {where_clause}",
                params,
            )
            row = await cursor.fetchone()
            total = row["count"]

            # Get sessions
            cursor = await db.execute(
                f"""
                SELECT * FROM synchronizer_sessions
                {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            )
            rows = await cursor.fetchall()

            sessions = [
                SynchronizerSession(
                    id=row["id"],
                    name=row["name"],
                    master_profile_id=row["master_profile_id"],
                    follower_profile_ids=json.loads(row["follower_profile_ids"]),
                    mirror_mouse=bool(row["mirror_mouse"]),
                    mirror_keyboard=bool(row["mirror_keyboard"]),
                    mirror_scroll=bool(row["mirror_scroll"]),
                    mirror_navigation=bool(row["mirror_navigation"]),
                    delay_variance_ms=row["delay_variance_ms"],
                    status=row["status"],
                    last_active_at=row["last_active_at"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

            return sessions, total

    @staticmethod
    async def update(
        session_id: str,
        name: str | None = None,
        follower_profile_ids: list[str] | None = None,
        mirror_mouse: bool | None = None,
        mirror_keyboard: bool | None = None,
        mirror_scroll: bool | None = None,
        mirror_navigation: bool | None = None,
        delay_variance_ms: int | None = None,
    ) -> SynchronizerSession | None:
        """Update a session."""
        async with get_db() as db:
            updates = []
            params: list = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)
            if follower_profile_ids is not None:
                updates.append("follower_profile_ids = ?")
                params.append(json.dumps(follower_profile_ids))
            if mirror_mouse is not None:
                updates.append("mirror_mouse = ?")
                params.append(mirror_mouse)
            if mirror_keyboard is not None:
                updates.append("mirror_keyboard = ?")
                params.append(mirror_keyboard)
            if mirror_scroll is not None:
                updates.append("mirror_scroll = ?")
                params.append(mirror_scroll)
            if mirror_navigation is not None:
                updates.append("mirror_navigation = ?")
                params.append(mirror_navigation)
            if delay_variance_ms is not None:
                updates.append("delay_variance_ms = ?")
                params.append(delay_variance_ms)

            if not updates:
                return await SynchronizerRepository.get_by_id(session_id)

            params.append(session_id)

            await db.execute(
                f"UPDATE synchronizer_sessions SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            await db.commit()

            logger.info("synchronizer_session_updated", session_id=session_id)

        return await SynchronizerRepository.get_by_id(session_id)

    @staticmethod
    async def update_status(
        session_id: str,
        status: Literal["inactive", "active", "paused"],
    ) -> bool:
        """
        Update session status.

        Args:
            session_id: Session ID
            status: New status

        Returns:
            True if updated
        """
        async with get_db() as db:
            now = int(datetime.utcnow().timestamp())

            cursor = await db.execute(
                """
                UPDATE synchronizer_sessions
                SET status = ?, last_active_at = ?
                WHERE id = ?
                """,
                (status, now if status == "active" else None, session_id),
            )
            await db.commit()

            updated = cursor.rowcount > 0
            if updated:
                logger.info(
                    "synchronizer_session_status_updated",
                    session_id=session_id,
                    status=status,
                )

            return updated

    @staticmethod
    async def delete(session_id: str) -> bool:
        """Delete a session."""
        async with get_db() as db:
            cursor = await db.execute(
                "DELETE FROM synchronizer_sessions WHERE id = ?",
                (session_id,),
            )
            await db.commit()

            deleted = cursor.rowcount > 0
            if deleted:
                logger.info("synchronizer_session_deleted", session_id=session_id)

            return deleted

    @staticmethod
    async def get_by_master_profile(master_profile_id: str) -> list[SynchronizerSession]:
        """Get all sessions where profile is master."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM synchronizer_sessions WHERE master_profile_id = ?",
                (master_profile_id,),
            )
            rows = await cursor.fetchall()

            return [
                SynchronizerSession(
                    id=row["id"],
                    name=row["name"],
                    master_profile_id=row["master_profile_id"],
                    follower_profile_ids=json.loads(row["follower_profile_ids"]),
                    mirror_mouse=bool(row["mirror_mouse"]),
                    mirror_keyboard=bool(row["mirror_keyboard"]),
                    mirror_scroll=bool(row["mirror_scroll"]),
                    mirror_navigation=bool(row["mirror_navigation"]),
                    delay_variance_ms=row["delay_variance_ms"],
                    status=row["status"],
                    last_active_at=row["last_active_at"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]

    @staticmethod
    async def get_active_sessions() -> list[SynchronizerSession]:
        """Get all active sessions."""
        async with get_db() as db:
            cursor = await db.execute(
                "SELECT * FROM synchronizer_sessions WHERE status = 'active'",
            )
            rows = await cursor.fetchall()

            return [
                SynchronizerSession(
                    id=row["id"],
                    name=row["name"],
                    master_profile_id=row["master_profile_id"],
                    follower_profile_ids=json.loads(row["follower_profile_ids"]),
                    mirror_mouse=bool(row["mirror_mouse"]),
                    mirror_keyboard=bool(row["mirror_keyboard"]),
                    mirror_scroll=bool(row["mirror_scroll"]),
                    mirror_navigation=bool(row["mirror_navigation"]),
                    delay_variance_ms=row["delay_variance_ms"],
                    status=row["status"],
                    last_active_at=row["last_active_at"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]
