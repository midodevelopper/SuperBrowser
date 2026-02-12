"""
Run Instance Repository

Database operations for tracking browser session instances.
"""

import json
from typing import Any
from uuid import uuid4

import structlog

from src.db.models import RunInstance, current_timestamp
from src.db.repository import execute_insert, execute_query, execute_write

logger = structlog.get_logger(__name__)


class RunInstanceRepository:
    """Repository for run instance database operations."""

    @staticmethod
    async def create(
        profile_id: str,
        pid: int | None = None,
        status: str = "STARTING",
        log_path: str | None = None,
    ) -> RunInstance:
        """
        Create a new run instance record.

        Args:
            profile_id: Profile UUID
            pid: Process ID of the browser
            status: Initial status (STARTING, RUNNING, STOPPED, FAILED)
            log_path: Path to log file

        Returns:
            RunInstance: Created instance
        """
        run_id = str(uuid4())
        now = current_timestamp()

        query = """
            INSERT INTO run_instances (
                id, profile_id, pid, status, start_ts, log_path
            ) VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (run_id, profile_id, pid, status, now, log_path)

        await execute_insert(query, params)
        logger.info(
            "run_instance_created",
            run_id=run_id,
            profile_id=profile_id,
            status=status,
        )

        return RunInstance(
            id=run_id,
            profile_id=profile_id,
            pid=pid,
            status=status,
            start_ts=now,
            log_path=log_path,
        )

    @staticmethod
    async def get_by_id(run_id: str) -> RunInstance | None:
        """Get a run instance by ID."""
        query = "SELECT * FROM run_instances WHERE id = ?"
        rows = await execute_query(query, (run_id,))

        if not rows:
            return None

        return RunInstanceRepository._row_to_instance(rows[0])

    @staticmethod
    async def get_active_by_profile(profile_id: str) -> RunInstance | None:
        """
        Get the currently active run instance for a profile.

        Args:
            profile_id: Profile UUID

        Returns:
            Active RunInstance or None if profile is not running
        """
        query = """
            SELECT * FROM run_instances
            WHERE profile_id = ?
            AND status IN ('STARTING', 'RUNNING')
            ORDER BY start_ts DESC
            LIMIT 1
        """
        rows = await execute_query(query, (profile_id,))

        if not rows:
            return None

        return RunInstanceRepository._row_to_instance(rows[0])

    @staticmethod
    async def get_latest_by_profile(profile_id: str) -> RunInstance | None:
        """
        Get the most recent run instance for a profile.

        Args:
            profile_id: Profile UUID

        Returns:
            Most recent RunInstance or None
        """
        query = """
            SELECT * FROM run_instances
            WHERE profile_id = ?
            ORDER BY start_ts DESC
            LIMIT 1
        """
        rows = await execute_query(query, (profile_id,))

        if not rows:
            return None

        return RunInstanceRepository._row_to_instance(rows[0])

    @staticmethod
    async def update_status(
        run_id: str,
        status: str,
        pid: int | None = None,
        error_message: str | None = None,
    ) -> bool:
        """
        Update the status of a run instance.

        Args:
            run_id: Run instance UUID
            status: New status
            pid: Process ID (optional)
            error_message: Error message if failed (optional)

        Returns:
            True if updated, False if not found
        """
        set_clauses = ["status = ?"]
        params: list[Any] = [status]

        if pid is not None:
            set_clauses.append("pid = ?")
            params.append(pid)

        if error_message is not None:
            set_clauses.append("error_message = ?")
            params.append(error_message)

        # Set end_ts if status is terminal
        if status in ("STOPPED", "FAILED"):
            set_clauses.append("end_ts = ?")
            params.append(current_timestamp())

        params.append(run_id)

        query = f"UPDATE run_instances SET {', '.join(set_clauses)} WHERE id = ?"
        rows_affected = await execute_write(query, tuple(params))

        if rows_affected > 0:
            logger.info("run_instance_status_updated", run_id=run_id, status=status)
            return True
        return False

    @staticmethod
    async def mark_running(run_id: str, pid: int) -> bool:
        """Mark a run instance as running with its PID."""
        return await RunInstanceRepository.update_status(run_id, "RUNNING", pid=pid)

    @staticmethod
    async def mark_stopped(run_id: str) -> bool:
        """Mark a run instance as stopped."""
        return await RunInstanceRepository.update_status(run_id, "STOPPED")

    @staticmethod
    async def mark_failed(run_id: str, error_message: str) -> bool:
        """Mark a run instance as failed with an error message."""
        return await RunInstanceRepository.update_status(
            run_id, "FAILED", error_message=error_message
        )

    @staticmethod
    async def get_all_active() -> list[RunInstance]:
        """Get all currently active run instances."""
        query = """
            SELECT * FROM run_instances
            WHERE status IN ('STARTING', 'RUNNING')
            ORDER BY start_ts DESC
        """
        rows = await execute_query(query, ())
        return [RunInstanceRepository._row_to_instance(row) for row in rows]

    @staticmethod
    async def get_all(
        limit: int = 100,
        offset: int = 0,
        profile_id: str | None = None,
        status: str | None = None,
    ) -> tuple[list[RunInstance], int]:
        """
        Get all run instances with optional filtering.

        Args:
            limit: Maximum items to return
            offset: Number of items to skip
            profile_id: Filter by profile ID
            status: Filter by status (STARTING, RUNNING, STOPPED, FAILED)

        Returns:
            Tuple of (run instances list, total count)
        """
        # Build WHERE clause
        where_clauses = []
        params: list[Any] = []

        if profile_id:
            where_clauses.append("profile_id = ?")
            params.append(profile_id)
        if status:
            where_clauses.append("status = ?")
            params.append(status.upper())

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # Get total count
        count_query = f"SELECT COUNT(*) as count FROM run_instances {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        # Get instances
        query = f"""
            SELECT * FROM run_instances
            {where_sql}
            ORDER BY start_ts DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = await execute_query(query, tuple(params))

        instances = [RunInstanceRepository._row_to_instance(row) for row in rows]
        return instances, total

    @staticmethod
    async def cleanup_stale_instances(
        stale_threshold_seconds: int = 3600,
    ) -> int:
        """
        Mark stale instances (no end_ts, old start_ts) as failed.

        Args:
            stale_threshold_seconds: How old an instance must be to be considered stale

        Returns:
            Number of instances cleaned up
        """
        cutoff = current_timestamp() - stale_threshold_seconds

        query = """
            UPDATE run_instances
            SET status = 'FAILED',
                end_ts = ?,
                error_message = 'Marked as stale during cleanup'
            WHERE status IN ('STARTING', 'RUNNING')
            AND start_ts < ?
        """
        now = current_timestamp()
        rows_affected = await execute_write(query, (now, cutoff))

        if rows_affected > 0:
            logger.info("stale_instances_cleaned", count=rows_affected)

        return rows_affected

    @staticmethod
    def _row_to_instance(row: dict[str, Any]) -> RunInstance:
        """Convert a database row to a RunInstance object."""
        return RunInstance(
            id=row["id"],
            profile_id=row["profile_id"],
            pid=row.get("pid"),
            status=row.get("status", "STOPPED"),
            start_ts=row.get("start_ts", 0),
            end_ts=row.get("end_ts"),
            log_path=row.get("log_path"),
            error_message=row.get("error_message"),
        )
