"""
GUI Logs Repository

Database operations for storing and querying frontend GUI logs
(console errors, unhandled exceptions, network errors, CSP violations).
"""

import json
from typing import Any
from datetime import datetime, timezone

import structlog

from src.db.repository import execute_insert, execute_many, execute_query, execute_write

logger = structlog.get_logger(__name__)


def current_timestamp_ms() -> int:
    """Get current unix timestamp in milliseconds."""
    return int(datetime.now(timezone.utc).timestamp() * 1000)


class GUILogsRepository:
    """Repository for GUI frontend log operations."""

    @staticmethod
    async def add_log(
        level: str,
        source: str,
        message: str,
        stack_trace: str | None = None,
        url: str | None = None,
        line_number: int | None = None,
        column_number: int | None = None,
        user_agent: str | None = None,
        details: dict[str, Any] | None = None,
        # Enhanced fields
        correlation_id: str | None = None,
        error_category: str | None = None,
        error_severity: str | None = None,
        user_action: str | None = None,
        component_name: str | None = None,
        profile_id: str | None = None,
        request_id: str | None = None,
        duration_ms: int | None = None,
        resolution_hint: str | None = None,
    ) -> int:
        """
        Add a GUI log entry.

        Args:
            level: Log level (error, warn, info, debug)
            source: Source type (console, error, unhandledrejection, network, csp, user_action, api, performance, component)
            message: Log message
            stack_trace: Stack trace if available
            url: Source URL
            line_number: Source line number
            column_number: Source column number
            user_agent: Browser user agent
            details: Additional details
            correlation_id: Session correlation ID for tracing
            error_category: Error category for classification
            error_severity: Error severity level
            user_action: Type of user action
            component_name: React component name
            profile_id: Associated profile ID
            request_id: Request correlation ID
            duration_ms: Duration in milliseconds
            resolution_hint: Hint for resolving the error

        Returns:
            Inserted row ID
        """
        ts = current_timestamp_ms()

        query = """
            INSERT INTO gui_logs (
                ts, level, source, message, stack_trace, url,
                line_number, column_number, user_agent, details_json,
                correlation_id, error_category, error_severity, user_action,
                component_name, profile_id, request_id, duration_ms, resolution_hint
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            ts,
            level,
            source,
            message[:10000] if message else "",
            stack_trace[:50000] if stack_trace else None,
            url[:2000] if url else None,
            line_number,
            column_number,
            user_agent[:500] if user_agent else None,
            json.dumps(details) if details else None,
            correlation_id[:100] if correlation_id else None,
            error_category[:50] if error_category else None,
            error_severity[:20] if error_severity else None,
            user_action[:50] if user_action else None,
            component_name[:100] if component_name else None,
            profile_id[:50] if profile_id else None,
            request_id[:100] if request_id else None,
            duration_ms,
            resolution_hint[:500] if resolution_hint else None,
        )

        row_id = await execute_insert(query, params)

        # Log with enhanced context for errors
        log_data: dict[str, Any] = {
            "level": level,
            "source": source,
            "message": message[:100] if message else None,
            "row_id": row_id,
        }
        if error_category:
            log_data["error_category"] = error_category
        if error_severity:
            log_data["error_severity"] = error_severity
        if profile_id:
            log_data["profile_id"] = profile_id
        if correlation_id:
            log_data["correlation_id"] = correlation_id

        logger.info("gui_log_captured", **log_data)

        # Update error summary if this is an error
        if level == "error" and error_category:
            await GUILogsRepository._update_error_summary(
                message=message,
                error_category=error_category,
                error_severity=error_severity or "medium",
                resolution_hint=resolution_hint,
                correlation_id=correlation_id,
                profile_id=profile_id,
                component_name=component_name,
                url=url,
            )

        return row_id

    @staticmethod
    async def _update_error_summary(
        message: str,
        error_category: str,
        error_severity: str,
        resolution_hint: str | None,
        correlation_id: str | None,
        profile_id: str | None,
        component_name: str | None,
        url: str | None,
    ) -> None:
        """Update or create error summary for pattern tracking."""
        import hashlib

        # Create a normalized hash of the error message
        normalized = message[:500].lower().strip()
        # Remove specific IDs/numbers that would make identical errors unique
        import re
        normalized = re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '<uuid>', normalized)
        normalized = re.sub(r'\d+', '<n>', normalized)
        error_hash = hashlib.md5(normalized.encode()).hexdigest()[:16]

        ts = current_timestamp_ms()

        # Try to update existing summary
        update_query = """
            UPDATE error_summaries SET
                occurrence_count = occurrence_count + 1,
                last_seen = ?,
                last_correlation_id = COALESCE(?, last_correlation_id),
                last_profile_id = COALESCE(?, last_profile_id),
                affected_components = CASE
                    WHEN ? IS NOT NULL AND affected_components NOT LIKE '%' || ? || '%'
                    THEN json_insert(COALESCE(affected_components, '[]'), '$[#]', ?)
                    ELSE affected_components
                END,
                affected_urls = CASE
                    WHEN ? IS NOT NULL AND affected_urls NOT LIKE '%' || ? || '%'
                    THEN json_insert(COALESCE(affected_urls, '[]'), '$[#]', ?)
                    ELSE affected_urls
                END
            WHERE error_hash = ?
        """
        try:
            updated = await execute_write(update_query, (
                ts, correlation_id, profile_id,
                component_name, component_name, component_name,
                url, url, url,
                error_hash,
            ))

            if updated == 0:
                # Insert new summary
                insert_query = """
                    INSERT INTO error_summaries (
                        error_hash, error_category, error_severity, first_message,
                        resolution_hint, first_seen, last_seen, last_correlation_id,
                        last_profile_id, affected_components, affected_urls
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                components_json = json.dumps([component_name]) if component_name else "[]"
                urls_json = json.dumps([url]) if url else "[]"

                await execute_insert(insert_query, (
                    error_hash, error_category, error_severity, message[:1000],
                    resolution_hint, ts, ts, correlation_id, profile_id,
                    components_json, urls_json,
                ))
        except Exception as e:
            # Don't fail the main log operation if summary fails
            logger.debug("error_summary_update_failed", error=str(e))

    @staticmethod
    async def add_batch(logs: list[dict[str, Any]]) -> int:
        """
        Add multiple GUI log entries efficiently in a single transaction.

        Args:
            logs: List of log entries

        Returns:
            Number of entries added
        """
        if not logs:
            return 0

        ts = current_timestamp_ms()

        # Build all parameters for batch insert
        params_list: list[tuple[Any, ...]] = []
        for log in logs:
            message = log.get("message", "")
            stack_trace = log.get("stack_trace")
            url = log.get("url")
            user_agent = log.get("user_agent")
            details = log.get("details")
            correlation_id = log.get("correlation_id")
            error_category = log.get("error_category")
            error_severity = log.get("error_severity")
            user_action = log.get("user_action")
            component_name = log.get("component_name")
            profile_id = log.get("profile_id")
            request_id = log.get("request_id")
            resolution_hint = log.get("resolution_hint")

            params_list.append((
                ts,
                log.get("level", "info"),
                log.get("source", "unknown"),
                message[:10000] if message else "",
                stack_trace[:50000] if stack_trace else None,
                url[:2000] if url else None,
                log.get("line_number"),
                log.get("column_number"),
                user_agent[:500] if user_agent else None,
                json.dumps(details) if details else None,
                correlation_id[:100] if correlation_id else None,
                error_category[:50] if error_category else None,
                error_severity[:20] if error_severity else None,
                user_action[:50] if user_action else None,
                component_name[:100] if component_name else None,
                profile_id[:50] if profile_id else None,
                request_id[:100] if request_id else None,
                log.get("duration_ms"),
                resolution_hint[:500] if resolution_hint else None,
            ))

        # Insert all logs in a single transaction
        query = """
            INSERT INTO gui_logs (
                ts, level, source, message, stack_trace, url,
                line_number, column_number, user_agent, details_json,
                correlation_id, error_category, error_severity, user_action,
                component_name, profile_id, request_id, duration_ms, resolution_hint
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        try:
            count = await execute_many(query, params_list)

            # Log a single summary instead of per-entry logging
            if count > 0:
                # Get a sample correlation_id for context
                sample_correlation = None
                for log in logs:
                    if log.get("correlation_id"):
                        sample_correlation = log.get("correlation_id")
                        break

                logger.info(
                    "gui_logs_batch_captured",
                    count=count,
                    correlation_id=sample_correlation,
                )

            return count
        except Exception as e:
            logger.error("gui_log_batch_failed", error=str(e), count=len(logs))
            # Fallback to individual inserts if batch fails
            count = 0
            for log in logs:
                try:
                    await GUILogsRepository.add_log(
                        level=log.get("level", "error"),
                        source=log.get("source", "unknown"),
                        message=log.get("message", ""),
                        stack_trace=log.get("stack_trace"),
                        url=log.get("url"),
                        line_number=log.get("line_number"),
                        column_number=log.get("column_number"),
                        user_agent=log.get("user_agent"),
                        details=log.get("details"),
                        correlation_id=log.get("correlation_id"),
                        error_category=log.get("error_category"),
                        error_severity=log.get("error_severity"),
                        user_action=log.get("user_action"),
                        component_name=log.get("component_name"),
                        profile_id=log.get("profile_id"),
                        request_id=log.get("request_id"),
                        duration_ms=log.get("duration_ms"),
                        resolution_hint=log.get("resolution_hint"),
                    )
                    count += 1
                except Exception:
                    pass
            return count

    @staticmethod
    async def get_logs(
        level: str | None = None,
        source: str | None = None,
        from_ts: int | None = None,
        to_ts: int | None = None,
        text_search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Get GUI logs with optional filtering.

        Args:
            level: Filter by level
            source: Filter by source
            from_ts: Filter from timestamp (ms)
            to_ts: Filter to timestamp (ms)
            text_search: Search in message
            limit: Max entries
            offset: Skip count

        Returns:
            Tuple of (logs list, total count)
        """
        conditions = []
        params: list[Any] = []

        if level:
            conditions.append("level = ?")
            params.append(level)

        if source:
            conditions.append("source = ?")
            params.append(source)

        if from_ts:
            conditions.append("ts >= ?")
            params.append(from_ts)

        if to_ts:
            conditions.append("ts <= ?")
            params.append(to_ts)

        if text_search:
            conditions.append("message LIKE ?")
            params.append(f"%{text_search}%")

        where_sql = "WHERE " + " AND ".join(conditions) if conditions else ""

        # Get total count
        count_query = f"SELECT COUNT(*) as count FROM gui_logs {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        # Get logs
        query = f"""
            SELECT id, ts, level, source, message, stack_trace, url,
                   line_number, column_number, user_agent, details_json,
                   correlation_id, error_category, error_severity, user_action,
                   component_name, profile_id, request_id, duration_ms, resolution_hint
            FROM gui_logs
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
    async def get_summary() -> dict[str, Any]:
        """
        Get summary statistics for GUI logs.

        Returns:
            Summary dict with counts by level and source
        """
        # By level
        level_query = """
            SELECT level, COUNT(*) as count
            FROM gui_logs
            GROUP BY level
        """
        level_rows = await execute_query(level_query, ())
        by_level = {row["level"]: row["count"] for row in level_rows}

        # By source
        source_query = """
            SELECT source, COUNT(*) as count
            FROM gui_logs
            GROUP BY source
        """
        source_rows = await execute_query(source_query, ())
        by_source = {row["source"]: row["count"] for row in source_rows}

        # Recent (last hour)
        one_hour_ago = current_timestamp_ms() - (60 * 60 * 1000)
        recent_query = """
            SELECT COUNT(*) as count
            FROM gui_logs
            WHERE ts >= ?
        """
        recent_rows = await execute_query(recent_query, (one_hour_ago,))
        recent_count = recent_rows[0]["count"] if recent_rows else 0

        # Total
        total_query = "SELECT COUNT(*) as count FROM gui_logs"
        total_rows = await execute_query(total_query, ())
        total = total_rows[0]["count"] if total_rows else 0

        return {
            "total": total,
            "recent_hour": recent_count,
            "by_level": by_level,
            "by_source": by_source,
        }

    @staticmethod
    async def delete_old_logs(retention_days: int = 7) -> int:
        """
        Delete GUI logs older than retention period.

        Args:
            retention_days: Number of days to retain

        Returns:
            Number of deleted rows
        """
        cutoff_ms = current_timestamp_ms() - (retention_days * 24 * 60 * 60 * 1000)

        query = "DELETE FROM gui_logs WHERE ts < ?"
        deleted = await execute_write(query, (cutoff_ms,))

        if deleted > 0:
            logger.info(
                "gui_logs_cleaned_up",
                deleted_count=deleted,
                retention_days=retention_days,
            )

        return deleted

    @staticmethod
    async def clear_all() -> int:
        """
        Clear all GUI logs.

        Returns:
            Number of deleted rows
        """
        query = "DELETE FROM gui_logs"
        return await execute_write(query, ())

    @staticmethod
    async def get_error_summaries(
        category: str | None = None,
        severity: str | None = None,
        is_resolved: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int, int, int]:
        """
        Get error summaries for pattern analysis.

        Args:
            category: Filter by error category
            severity: Filter by severity
            is_resolved: Filter by resolution status
            limit: Max entries
            offset: Skip count

        Returns:
            Tuple of (summaries list, total count, unresolved count, critical count)
        """
        conditions = []
        params: list[Any] = []

        if category:
            conditions.append("error_category = ?")
            params.append(category)

        if severity:
            conditions.append("error_severity = ?")
            params.append(severity)

        if is_resolved is not None:
            conditions.append("is_resolved = ?")
            params.append(1 if is_resolved else 0)

        where_sql = "WHERE " + " AND ".join(conditions) if conditions else ""

        # Get total count
        count_query = f"SELECT COUNT(*) as count FROM error_summaries {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        # Get unresolved count
        unresolved_query = "SELECT COUNT(*) as count FROM error_summaries WHERE is_resolved = 0"
        unresolved_rows = await execute_query(unresolved_query, ())
        unresolved = unresolved_rows[0]["count"] if unresolved_rows else 0

        # Get critical count
        critical_query = "SELECT COUNT(*) as count FROM error_summaries WHERE error_severity = 'critical' AND is_resolved = 0"
        critical_rows = await execute_query(critical_query, ())
        critical = critical_rows[0]["count"] if critical_rows else 0

        # Get summaries
        query = f"""
            SELECT id, error_hash, error_category, error_severity, first_message,
                   resolution_hint, occurrence_count, first_seen, last_seen,
                   last_correlation_id, last_profile_id, is_resolved, resolved_at,
                   resolution_notes, affected_components, affected_urls
            FROM error_summaries
            {where_sql}
            ORDER BY last_seen DESC
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])
        rows = await execute_query(query, tuple(params))

        summaries = []
        for row in rows:
            summary = dict(row)
            summary["is_resolved"] = bool(summary.get("is_resolved", 0))
            # Parse JSON arrays
            try:
                summary["affected_components"] = json.loads(summary.get("affected_components") or "[]")
            except json.JSONDecodeError:
                summary["affected_components"] = []
            try:
                summary["affected_urls"] = json.loads(summary.get("affected_urls") or "[]")
            except json.JSONDecodeError:
                summary["affected_urls"] = []
            summaries.append(summary)

        return summaries, total, unresolved, critical

    @staticmethod
    async def mark_error_resolved(
        error_hash: str,
        resolution_notes: str | None = None,
    ) -> bool:
        """
        Mark an error pattern as resolved.

        Args:
            error_hash: Error hash to mark as resolved
            resolution_notes: Notes about how the error was resolved

        Returns:
            True if error was found and updated
        """
        ts = current_timestamp_ms()
        query = """
            UPDATE error_summaries SET
                is_resolved = 1,
                resolved_at = ?,
                resolution_notes = ?
            WHERE error_hash = ?
        """
        updated = await execute_write(query, (ts, resolution_notes, error_hash))
        return updated > 0

    @staticmethod
    async def get_by_correlation_id(
        correlation_id: str,
        limit: int = 100,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Get all logs for a specific correlation ID.

        Args:
            correlation_id: Correlation ID to search for
            limit: Max entries

        Returns:
            Tuple of (logs list, total count)
        """
        count_query = "SELECT COUNT(*) as count FROM gui_logs WHERE correlation_id = ?"
        count_rows = await execute_query(count_query, (correlation_id,))
        total = count_rows[0]["count"] if count_rows else 0

        query = """
            SELECT id, ts, level, source, message, stack_trace, url,
                   line_number, column_number, user_agent, details_json,
                   correlation_id, error_category, error_severity, user_action,
                   component_name, profile_id, request_id, duration_ms, resolution_hint
            FROM gui_logs
            WHERE correlation_id = ?
            ORDER BY ts ASC
            LIMIT ?
        """
        rows = await execute_query(query, (correlation_id, limit))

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
    async def get_by_profile_id(
        profile_id: str,
        level: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """
        Get all logs for a specific profile.

        Args:
            profile_id: Profile ID to search for
            level: Optional level filter
            limit: Max entries
            offset: Skip count

        Returns:
            Tuple of (logs list, total count)
        """
        conditions = ["profile_id = ?"]
        params: list[Any] = [profile_id]

        if level:
            conditions.append("level = ?")
            params.append(level)

        where_sql = "WHERE " + " AND ".join(conditions)

        count_query = f"SELECT COUNT(*) as count FROM gui_logs {where_sql}"
        count_rows = await execute_query(count_query, tuple(params))
        total = count_rows[0]["count"] if count_rows else 0

        query = f"""
            SELECT id, ts, level, source, message, stack_trace, url,
                   line_number, column_number, user_agent, details_json,
                   correlation_id, error_category, error_severity, user_action,
                   component_name, profile_id, request_id, duration_ms, resolution_hint
            FROM gui_logs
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
