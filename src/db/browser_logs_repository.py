"""
Browser Logs Repository

Database operations for storing and querying browser DevTools logs
(console, network, errors, navigation events).
"""

import json
from typing import Any
from datetime import datetime, timezone

import structlog

from src.db.repository import execute_insert, execute_query, execute_write

logger = structlog.get_logger(__name__)


def current_timestamp_ms() -> int:
    """Get current unix timestamp in milliseconds."""
    return int(datetime.now(timezone.utc).timestamp() * 1000)


class BrowserLogsRepository:
    """Repository for browser log operations."""

    @staticmethod
    async def add_console_log(
        run_id: str,
        profile_id: str | None,
        level: str,
        message: str,
        url: str | None = None,
        line_number: int | None = None,
        column_number: int | None = None,
        stack_trace: str | None = None,
    ) -> int:
        """
        Add a browser console log entry.

        Args:
            run_id: Run instance ID
            profile_id: Profile ID
            level: Log level (log, info, warn, error, debug)
            message: Console message text
            url: Source URL
            line_number: Source line number
            column_number: Source column number
            stack_trace: Stack trace if available

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()
        details = {}
        if line_number is not None:
            details["line"] = line_number
        if column_number is not None:
            details["column"] = column_number
        if stack_trace:
            details["stack"] = stack_trace

        query = """
            INSERT INTO browser_logs (
                run_id, profile_id, ts, log_type, level, message, url, details_json
            ) VALUES (?, ?, ?, 'console', ?, ?, ?, ?)
        """
        params = (
            run_id,
            profile_id,
            ts,
            level,
            message[:10000] if message else None,  # Truncate very long messages
            url,
            json.dumps(details) if details else None,
        )

        return await execute_insert(query, params)

    @staticmethod
    async def add_page_error(
        run_id: str,
        profile_id: str | None,
        message: str,
        url: str | None = None,
        stack_trace: str | None = None,
    ) -> int:
        """
        Add a browser page error (uncaught exception).

        Args:
            run_id: Run instance ID
            profile_id: Profile ID
            message: Error message
            url: Page URL where error occurred
            stack_trace: Stack trace

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()
        details = {}
        if stack_trace:
            details["stack"] = stack_trace

        query = """
            INSERT INTO browser_logs (
                run_id, profile_id, ts, log_type, level, message, url, details_json
            ) VALUES (?, ?, ?, 'error', 'error', ?, ?, ?)
        """
        params = (
            run_id,
            profile_id,
            ts,
            message[:10000] if message else None,
            url,
            json.dumps(details) if details else None,
        )

        return await execute_insert(query, params)

    @staticmethod
    async def add_network_request(
        run_id: str,
        profile_id: str | None,
        url: str,
        method: str,
        resource_type: str | None = None,
        headers: dict[str, str] | None = None,
        post_data: str | None = None,
        request_id: str | None = None,
    ) -> int:
        """
        Add a network request log.

        Args:
            run_id: Run instance ID
            profile_id: Profile ID
            url: Request URL
            method: HTTP method
            resource_type: Resource type (document, script, xhr, etc.)
            headers: Request headers
            post_data: POST data if any
            request_id: Unique request identifier for matching responses

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()
        details = {"request_id": request_id} if request_id else {}
        if headers:
            # Only store key headers to avoid bloat
            important_headers = {
                k: v for k, v in headers.items()
                if k.lower() in ['content-type', 'authorization', 'user-agent', 'accept', 'origin', 'referer']
            }
            if important_headers:
                details["headers"] = important_headers
        if post_data:
            details["post_data"] = post_data[:1000]  # Truncate

        query = """
            INSERT INTO browser_logs (
                run_id, profile_id, ts, log_type, url, method, resource_type, details_json
            ) VALUES (?, ?, ?, 'request', ?, ?, ?, ?)
        """
        params = (
            run_id,
            profile_id,
            ts,
            url[:2000] if url else None,
            method,
            resource_type,
            json.dumps(details) if details else None,
        )

        return await execute_insert(query, params)

    @staticmethod
    async def add_network_response(
        run_id: str,
        profile_id: str | None,
        url: str,
        method: str,
        status_code: int,
        resource_type: str | None = None,
        size_bytes: int | None = None,
        duration_ms: int | None = None,
        headers: dict[str, str] | None = None,
        request_id: str | None = None,
    ) -> int:
        """
        Add a network response log.

        Args:
            run_id: Run instance ID
            profile_id: Profile ID
            url: Request URL
            method: HTTP method
            status_code: HTTP status code
            resource_type: Resource type
            size_bytes: Response size in bytes
            duration_ms: Request duration in milliseconds
            headers: Response headers
            request_id: Unique request identifier

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()
        details = {"request_id": request_id} if request_id else {}
        if headers:
            important_headers = {
                k: v for k, v in headers.items()
                if k.lower() in ['content-type', 'content-length', 'cache-control', 'set-cookie']
            }
            if important_headers:
                details["headers"] = important_headers

        query = """
            INSERT INTO browser_logs (
                run_id, profile_id, ts, log_type, url, method, status_code,
                resource_type, size_bytes, duration_ms, details_json
            ) VALUES (?, ?, ?, 'response', ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            run_id,
            profile_id,
            ts,
            url[:2000] if url else None,
            method,
            status_code,
            resource_type,
            size_bytes,
            duration_ms,
            json.dumps(details) if details else None,
        )

        return await execute_insert(query, params)

    @staticmethod
    async def add_network_failure(
        run_id: str,
        profile_id: str | None,
        url: str,
        method: str,
        error_text: str,
        resource_type: str | None = None,
    ) -> int:
        """
        Add a network failure log.

        Args:
            run_id: Run instance ID
            profile_id: Profile ID
            url: Request URL
            method: HTTP method
            error_text: Error description
            resource_type: Resource type

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()

        query = """
            INSERT INTO browser_logs (
                run_id, profile_id, ts, log_type, level, url, method,
                resource_type, message
            ) VALUES (?, ?, ?, 'network', 'error', ?, ?, ?, ?)
        """
        params = (
            run_id,
            profile_id,
            ts,
            url[:2000] if url else None,
            method,
            resource_type,
            error_text,
        )

        return await execute_insert(query, params)

    @staticmethod
    async def add_navigation(
        run_id: str,
        profile_id: str | None,
        url: str,
        navigation_type: str = "navigate",
    ) -> int:
        """
        Add a navigation log.

        Args:
            run_id: Run instance ID
            profile_id: Profile ID
            url: Navigation URL
            navigation_type: Type of navigation (navigate, reload, back, forward)

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()

        query = """
            INSERT INTO browser_logs (
                run_id, profile_id, ts, log_type, url, message
            ) VALUES (?, ?, ?, 'navigation', ?, ?)
        """
        params = (
            run_id,
            profile_id,
            ts,
            url[:2000] if url else None,
            navigation_type,
        )

        return await execute_insert(query, params)

    @staticmethod
    async def get_logs_by_run(
        run_id: str,
        log_type: str | None = None,
        level: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Get browser logs for a specific run.

        Args:
            run_id: Run instance ID
            log_type: Filter by log type (console, network, error, etc.)
            level: Filter by level (for console logs)
            limit: Max entries to return
            offset: Number to skip

        Returns:
            Tuple of (logs list, total count)
        """
        # Build WHERE clause
        conditions = ["run_id = ?"]
        params: list[Any] = [run_id]

        if log_type:
            conditions.append("log_type = ?")
            params.append(log_type)

        if level:
            conditions.append("level = ?")
            params.append(level)

        where_sql = "WHERE " + " AND ".join(conditions)

        # Get total count
        count_query = f"SELECT COUNT(*) as count FROM browser_logs {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        # Get logs
        query = f"""
            SELECT id, run_id, profile_id, ts, log_type, level, message, url,
                   method, status_code, resource_type, duration_ms, size_bytes, details_json
            FROM browser_logs
            {where_sql}
            ORDER BY ts DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = await execute_query(query, tuple(params))

        # Parse details_json
        logs = []
        for row in rows:
            log = dict(row)
            if log.get("details_json"):
                try:
                    log["details"] = json.loads(log["details_json"])
                except json.JSONDecodeError:
                    log["details"] = {}
            else:
                log["details"] = {}
            del log["details_json"]
            logs.append(log)

        return logs, total

    @staticmethod
    async def get_logs_by_profile(
        profile_id: str,
        log_type: str | None = None,
        level: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Get browser logs for a specific profile (across all runs).

        Args:
            profile_id: Profile ID
            log_type: Filter by log type
            level: Filter by level
            limit: Max entries
            offset: Skip count

        Returns:
            Tuple of (logs list, total count)
        """
        conditions = ["profile_id = ?"]
        params: list[Any] = [profile_id]

        if log_type:
            conditions.append("log_type = ?")
            params.append(log_type)

        if level:
            conditions.append("level = ?")
            params.append(level)

        where_sql = "WHERE " + " AND ".join(conditions)

        count_query = f"SELECT COUNT(*) as count FROM browser_logs {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        query = f"""
            SELECT id, run_id, profile_id, ts, log_type, level, message, url,
                   method, status_code, resource_type, duration_ms, size_bytes, details_json
            FROM browser_logs
            {where_sql}
            ORDER BY ts DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = await execute_query(query, tuple(params))

        logs = []
        for row in rows:
            log = dict(row)
            if log.get("details_json"):
                try:
                    log["details"] = json.loads(log["details_json"])
                except json.JSONDecodeError:
                    log["details"] = {}
            else:
                log["details"] = {}
            del log["details_json"]
            logs.append(log)

        return logs, total

    @staticmethod
    async def get_network_summary(run_id: str) -> dict[str, Any]:
        """
        Get network summary statistics for a run.

        Args:
            run_id: Run instance ID

        Returns:
            Summary dict with counts, sizes, timing
        """
        query = """
            SELECT
                COUNT(*) as total_requests,
                COUNT(CASE WHEN log_type = 'response' THEN 1 END) as completed,
                COUNT(CASE WHEN log_type = 'network' AND level = 'error' THEN 1 END) as failed,
                SUM(CASE WHEN log_type = 'response' THEN size_bytes ELSE 0 END) as total_bytes,
                AVG(CASE WHEN log_type = 'response' THEN duration_ms END) as avg_duration_ms,
                COUNT(CASE WHEN status_code >= 400 THEN 1 END) as error_responses
            FROM browser_logs
            WHERE run_id = ? AND log_type IN ('request', 'response', 'network')
        """
        rows = await execute_query(query, (run_id,))

        if rows:
            row = rows[0]
            return {
                "total_requests": row["total_requests"] or 0,
                "completed": row["completed"] or 0,
                "failed": row["failed"] or 0,
                "total_bytes": row["total_bytes"] or 0,
                "avg_duration_ms": round(row["avg_duration_ms"] or 0, 2),
                "error_responses": row["error_responses"] or 0,
            }

        return {
            "total_requests": 0,
            "completed": 0,
            "failed": 0,
            "total_bytes": 0,
            "avg_duration_ms": 0,
            "error_responses": 0,
        }

    @staticmethod
    async def get_console_summary(run_id: str) -> dict[str, int]:
        """
        Get console log summary for a run.

        Args:
            run_id: Run instance ID

        Returns:
            Dict with counts per level
        """
        query = """
            SELECT level, COUNT(*) as count
            FROM browser_logs
            WHERE run_id = ? AND log_type = 'console'
            GROUP BY level
        """
        rows = await execute_query(query, (run_id,))

        summary = {"log": 0, "info": 0, "warn": 0, "error": 0, "debug": 0}
        for row in rows:
            level = row["level"]
            if level in summary:
                summary[level] = row["count"]

        return summary

    @staticmethod
    async def delete_logs_for_run(run_id: str) -> int:
        """
        Delete all browser logs for a run.

        Args:
            run_id: Run instance ID

        Returns:
            Number of deleted rows
        """
        query = "DELETE FROM browser_logs WHERE run_id = ?"
        return await execute_write(query, (run_id,))

    @staticmethod
    async def delete_old_logs(retention_days: int = 7) -> int:
        """
        Delete browser logs older than retention period.

        Args:
            retention_days: Number of days to retain

        Returns:
            Number of deleted rows
        """
        cutoff_ms = current_timestamp_ms() - (retention_days * 24 * 60 * 60 * 1000)

        query = "DELETE FROM browser_logs WHERE ts < ?"
        deleted = await execute_write(query, (cutoff_ms,))

        if deleted > 0:
            logger.info(
                "browser_logs_cleaned_up",
                deleted_count=deleted,
                retention_days=retention_days,
            )

        return deleted
