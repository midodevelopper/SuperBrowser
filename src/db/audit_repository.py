"""
Audit Event Repository

Handles CRUD operations for audit_events table.
Audit events track important system actions for compliance and debugging.
"""

import json
from typing import Any
from uuid import uuid4
from datetime import datetime, timezone

import structlog

from src.db.repository import get_db, execute_query

logger = structlog.get_logger(__name__)


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid4())


def current_timestamp() -> int:
    """Get current unix timestamp in seconds."""
    return int(datetime.now(timezone.utc).timestamp())


class AuditRepository:
    """Repository for audit event operations."""

    @staticmethod
    async def create(
        event_type: str,
        actor: str,
        profile_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Create a new audit event.

        Args:
            event_type: Type of event (e.g., profile.start, profile.stop)
            actor: Who triggered the event (api, cli, system)
            profile_id: Optional associated profile ID
            details: Optional additional details as dict

        Returns:
            dict: Created audit event record
        """
        event_id = generate_uuid()
        ts = current_timestamp()
        details_json = json.dumps(details) if details else None

        async with get_db() as conn:
            await conn.execute(
                """
                INSERT INTO audit_events (id, ts, event_type, actor, profile_id, details_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (event_id, ts, event_type, actor, profile_id, details_json),
            )
            await conn.commit()

        logger.debug(
            "audit_event_created",
            event_id=event_id,
            event_type=event_type,
            actor=actor,
            profile_id=profile_id,
        )

        return {
            "id": event_id,
            "ts": ts,
            "event_type": event_type,
            "actor": actor,
            "profile_id": profile_id,
            "details": details,
        }

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        event_type: str | None = None,
        profile_id: str | None = None,
        actor: str | None = None,
        from_ts: int | None = None,
        to_ts: int | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Get audit events with optional filtering.

        Args:
            limit: Maximum number of events to return
            offset: Number of events to skip
            event_type: Filter by event type
            profile_id: Filter by profile ID
            actor: Filter by actor
            from_ts: Start timestamp filter (unix epoch seconds)
            to_ts: End timestamp filter (unix epoch seconds)

        Returns:
            tuple: (list of events, total count)
        """
        # Build WHERE clause
        conditions = []
        params: list[Any] = []

        if event_type:
            conditions.append("event_type = ?")
            params.append(event_type)

        if profile_id:
            conditions.append("profile_id = ?")
            params.append(profile_id)

        if actor:
            conditions.append("actor = ?")
            params.append(actor)

        if from_ts is not None:
            conditions.append("ts >= ?")
            params.append(from_ts)

        if to_ts is not None:
            conditions.append("ts <= ?")
            params.append(to_ts)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # Get total count
        count_query = f"SELECT COUNT(*) as count FROM audit_events {where_clause}"
        count_result = await execute_query(count_query, tuple(params))
        total = count_result[0]["count"] if count_result else 0

        # Get events
        query = f"""
            SELECT id, ts, event_type, actor, profile_id, details_json
            FROM audit_events
            {where_clause}
            ORDER BY ts DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])

        rows = await execute_query(query, tuple(params))

        # Parse details_json
        events = []
        for row in rows:
            event = dict(row)
            if event.get("details_json"):
                try:
                    event["details"] = json.loads(event["details_json"])
                except json.JSONDecodeError:
                    event["details"] = {}
            else:
                event["details"] = {}
            del event["details_json"]
            events.append(event)

        return events, total

    @staticmethod
    async def get_by_id(event_id: str) -> dict[str, Any] | None:
        """
        Get a single audit event by ID.

        Args:
            event_id: Event ID

        Returns:
            dict: Event record or None if not found
        """
        query = """
            SELECT id, ts, event_type, actor, profile_id, details_json
            FROM audit_events
            WHERE id = ?
        """
        rows = await execute_query(query, (event_id,))

        if not rows:
            return None

        event = dict(rows[0])
        if event.get("details_json"):
            try:
                event["details"] = json.loads(event["details_json"])
            except json.JSONDecodeError:
                event["details"] = {}
        else:
            event["details"] = {}
        del event["details_json"]

        return event

    @staticmethod
    async def delete_old_events(retention_days: int = 365) -> int:
        """
        Delete audit events older than retention period.

        Args:
            retention_days: Number of days to retain events

        Returns:
            int: Number of deleted events
        """
        cutoff_ts = current_timestamp() - (retention_days * 24 * 60 * 60)

        async with get_db() as conn:
            cursor = await conn.execute(
                "DELETE FROM audit_events WHERE ts < ?",
                (cutoff_ts,),
            )
            await conn.commit()
            deleted = cursor.rowcount

        if deleted > 0:
            logger.info(
                "audit_events_cleaned_up",
                deleted_count=deleted,
                retention_days=retention_days,
            )

        return deleted
