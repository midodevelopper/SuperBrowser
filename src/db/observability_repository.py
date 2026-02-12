"""
Observability Repository

Handles storage and retrieval of observability data:
- Performance metrics
- Profile lifecycle events
- System health metrics
- API metrics
- User sessions
- Feature usage
"""

import json
import os
import psutil
from typing import Any
from datetime import datetime, timezone
from pathlib import Path

import structlog

from src.db.repository import execute_insert, execute_query, execute_write, get_db

logger = structlog.get_logger(__name__)


def current_timestamp_ms() -> int:
    """Get current unix timestamp in milliseconds."""
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def current_hour_timestamp() -> int:
    """Get current hour timestamp (rounded down to hour)."""
    now = datetime.now(timezone.utc)
    return int(now.replace(minute=0, second=0, microsecond=0).timestamp() * 1000)


class PerformanceMetricsRepository:
    """Repository for performance metrics."""

    @staticmethod
    async def record(
        metric_type: str,
        metric_name: str,
        value: float,
        unit: str,
        source: str = "engine",
        profile_id: str | None = None,
        correlation_id: str | None = None,
        page_url: str | None = None,
        component_name: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> int:
        """Record a performance metric."""
        ts = current_timestamp_ms()

        query = """
            INSERT INTO performance_metrics (
                ts, metric_type, metric_name, value, unit, source,
                profile_id, correlation_id, page_url, component_name, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return await execute_insert(query, (
            ts, metric_type, metric_name, value, unit, source,
            profile_id, correlation_id, page_url, component_name,
            json.dumps(details) if details else None,
        ))

    @staticmethod
    async def get_metrics(
        metric_type: str | None = None,
        metric_name: str | None = None,
        from_ts: int | None = None,
        to_ts: int | None = None,
        profile_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get performance metrics with filtering."""
        conditions = []
        params: list[Any] = []

        if metric_type:
            conditions.append("metric_type = ?")
            params.append(metric_type)
        if metric_name:
            conditions.append("metric_name = ?")
            params.append(metric_name)
        if from_ts:
            conditions.append("ts >= ?")
            params.append(from_ts)
        if to_ts:
            conditions.append("ts <= ?")
            params.append(to_ts)
        if profile_id:
            conditions.append("profile_id = ?")
            params.append(profile_id)

        where_sql = "WHERE " + " AND ".join(conditions) if conditions else ""

        query = f"""
            SELECT * FROM performance_metrics
            {where_sql}
            ORDER BY ts DESC
            LIMIT ?
        """
        params.append(limit)

        rows = await execute_query(query, tuple(params))
        return [dict(row) for row in rows]

    @staticmethod
    async def get_aggregated(
        metric_type: str,
        metric_name: str,
        from_ts: int,
        to_ts: int,
    ) -> dict[str, Any]:
        """Get aggregated metrics (avg, min, max, p50, p95, p99)."""
        query = """
            SELECT
                COUNT(*) as count,
                AVG(value) as avg,
                MIN(value) as min,
                MAX(value) as max
            FROM performance_metrics
            WHERE metric_type = ? AND metric_name = ? AND ts >= ? AND ts <= ?
        """
        rows = await execute_query(query, (metric_type, metric_name, from_ts, to_ts))

        if not rows:
            return {"count": 0}

        result = dict(rows[0])

        # Get percentiles
        percentile_query = """
            SELECT value FROM performance_metrics
            WHERE metric_type = ? AND metric_name = ? AND ts >= ? AND ts <= ?
            ORDER BY value
        """
        values = await execute_query(percentile_query, (metric_type, metric_name, from_ts, to_ts))

        if values:
            sorted_values = [row["value"] for row in values]
            n = len(sorted_values)
            result["p50"] = sorted_values[int(n * 0.5)] if n > 0 else None
            result["p95"] = sorted_values[int(n * 0.95)] if n > 0 else None
            result["p99"] = sorted_values[int(n * 0.99)] if n > 0 else None

        return result


class ProfileLifecycleRepository:
    """Repository for profile lifecycle events."""

    @staticmethod
    async def record_event(
        profile_id: str,
        event_type: str,
        event_category: str,
        severity: str = "info",
        description: str | None = None,
        previous_value: str | None = None,
        new_value: str | None = None,
        run_id: str | None = None,
        browser_pid: int | None = None,
        exit_code: int | None = None,
        crash_reason: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> int:
        """Record a profile lifecycle event."""
        ts = current_timestamp_ms()

        query = """
            INSERT INTO profile_lifecycle_events (
                ts, profile_id, event_type, event_category, severity, description,
                previous_value, new_value, run_id, browser_pid, exit_code,
                crash_reason, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        row_id = await execute_insert(query, (
            ts, profile_id, event_type, event_category, severity, description,
            previous_value, new_value, run_id, browser_pid, exit_code,
            crash_reason, json.dumps(details) if details else None,
        ))

        logger.info(
            "profile_lifecycle_event",
            profile_id=profile_id,
            event_type=event_type,
            event_category=event_category,
            severity=severity,
        )

        return row_id

    @staticmethod
    async def get_events(
        profile_id: str | None = None,
        event_type: str | None = None,
        event_category: str | None = None,
        severity: str | None = None,
        from_ts: int | None = None,
        to_ts: int | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Get profile lifecycle events with filtering."""
        conditions = []
        params: list[Any] = []

        if profile_id:
            conditions.append("profile_id = ?")
            params.append(profile_id)
        if event_type:
            conditions.append("event_type = ?")
            params.append(event_type)
        if event_category:
            conditions.append("event_category = ?")
            params.append(event_category)
        if severity:
            conditions.append("severity = ?")
            params.append(severity)
        if from_ts:
            conditions.append("ts >= ?")
            params.append(from_ts)
        if to_ts:
            conditions.append("ts <= ?")
            params.append(to_ts)

        where_sql = "WHERE " + " AND ".join(conditions) if conditions else ""

        query = f"""
            SELECT * FROM profile_lifecycle_events
            {where_sql}
            ORDER BY ts DESC
            LIMIT ?
        """
        params.append(limit)

        rows = await execute_query(query, tuple(params))
        return [dict(row) for row in rows]

    @staticmethod
    async def get_crash_summary(days: int = 7) -> dict[str, Any]:
        """Get crash summary for the last N days."""
        from_ts = current_timestamp_ms() - (days * 24 * 60 * 60 * 1000)

        query = """
            SELECT
                COUNT(*) as total_crashes,
                COUNT(DISTINCT profile_id) as affected_profiles,
                crash_reason,
                COUNT(*) as count
            FROM profile_lifecycle_events
            WHERE event_type = 'crash' AND ts >= ?
            GROUP BY crash_reason
            ORDER BY count DESC
        """
        rows = await execute_query(query, (from_ts,))

        total_query = """
            SELECT COUNT(*) as total FROM profile_lifecycle_events
            WHERE event_type = 'crash' AND ts >= ?
        """
        total_rows = await execute_query(total_query, (from_ts,))
        total = total_rows[0]["total"] if total_rows else 0

        return {
            "total_crashes": total,
            "by_reason": [dict(row) for row in rows],
            "period_days": days,
        }


class SystemHealthRepository:
    """Repository for system health metrics."""

    @staticmethod
    async def record_health_snapshot() -> int:
        """Record current system health metrics."""
        ts = current_timestamp_ms()

        # Get system metrics using psutil
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        # Get database size
        db_path = Path(os.environ.get("PROGRAMDATA", "C:\\ProgramData")) / "SuperBrowser" / "data" / "superbrowser.sqlite"
        db_size = db_path.stat().st_size if db_path.exists() else 0

        # Get active profiles count
        active_query = "SELECT COUNT(*) as count FROM run_instances WHERE status = 'running'"
        active_rows = await execute_query(active_query, ())
        active_profiles = active_rows[0]["count"] if active_rows else 0

        # Get error count last hour
        hour_ago = ts - (60 * 60 * 1000)
        error_query = "SELECT COUNT(*) as count FROM gui_logs WHERE level = 'error' AND ts >= ?"
        error_rows = await execute_query(error_query, (hour_ago,))
        error_count = error_rows[0]["count"] if error_rows else 0

        query = """
            INSERT INTO system_health_metrics (
                ts, metric_type, cpu_percent, memory_used_bytes, memory_total_bytes,
                memory_percent, disk_used_bytes, disk_total_bytes, active_profiles,
                db_size_bytes, error_count_last_hour
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        return await execute_insert(query, (
            ts, "system", cpu_percent, memory.used, memory.total,
            memory.percent, disk.used, disk.total, active_profiles,
            db_size, error_count,
        ))

    @staticmethod
    async def get_latest() -> dict[str, Any] | None:
        """Get latest system health snapshot."""
        query = "SELECT * FROM system_health_metrics ORDER BY ts DESC LIMIT 1"
        rows = await execute_query(query, ())
        return dict(rows[0]) if rows else None

    @staticmethod
    async def get_history(
        hours: int = 24,
        interval_minutes: int = 5,
    ) -> list[dict[str, Any]]:
        """Get health history with optional downsampling."""
        from_ts = current_timestamp_ms() - (hours * 60 * 60 * 1000)

        # Get all data points
        query = """
            SELECT * FROM system_health_metrics
            WHERE ts >= ?
            ORDER BY ts ASC
        """
        rows = await execute_query(query, (from_ts,))

        # Downsample if needed
        if interval_minutes > 1 and len(rows) > hours * 60 // interval_minutes:
            interval_ms = interval_minutes * 60 * 1000
            downsampled = []
            current_bucket = None
            bucket_items = []

            for row in rows:
                bucket = row["ts"] // interval_ms
                if current_bucket is None:
                    current_bucket = bucket
                    bucket_items = [row]
                elif bucket == current_bucket:
                    bucket_items.append(row)
                else:
                    # Average the bucket
                    if bucket_items:
                        avg_row = dict(bucket_items[0])
                        for key in ["cpu_percent", "memory_percent"]:
                            if key in avg_row:
                                avg_row[key] = sum(r[key] for r in bucket_items) / len(bucket_items)
                        downsampled.append(avg_row)
                    current_bucket = bucket
                    bucket_items = [row]

            if bucket_items:
                avg_row = dict(bucket_items[0])
                for key in ["cpu_percent", "memory_percent"]:
                    if key in avg_row:
                        avg_row[key] = sum(r[key] for r in bucket_items) / len(bucket_items)
                downsampled.append(avg_row)

            return downsampled

        return [dict(row) for row in rows]


class APIMetricsRepository:
    """Repository for API metrics aggregation."""

    @staticmethod
    async def record_request(
        endpoint: str,
        method: str,
        status_code: int,
        latency_ms: float,
        request_bytes: int = 0,
        response_bytes: int = 0,
    ) -> None:
        """Record an API request metric."""
        hour_ts = current_hour_timestamp()
        is_success = 200 <= status_code < 400

        # Upsert into hourly metrics
        query = """
            INSERT INTO api_metrics_hourly (
                hour_ts, endpoint, method, request_count, success_count, error_count,
                avg_latency_ms, max_latency_ms, total_request_bytes, total_response_bytes
            ) VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(hour_ts, endpoint, method) DO UPDATE SET
                request_count = request_count + 1,
                success_count = success_count + ?,
                error_count = error_count + ?,
                avg_latency_ms = (avg_latency_ms * request_count + ?) / (request_count + 1),
                max_latency_ms = MAX(max_latency_ms, ?),
                total_request_bytes = total_request_bytes + ?,
                total_response_bytes = total_response_bytes + ?
        """

        async with get_db() as conn:
            await conn.execute(query, (
                hour_ts, endpoint, method,
                1 if is_success else 0, 0 if is_success else 1,
                latency_ms, latency_ms, request_bytes, response_bytes,
                1 if is_success else 0, 0 if is_success else 1,
                latency_ms, latency_ms, request_bytes, response_bytes,
            ))
            await conn.commit()

    @staticmethod
    async def get_hourly_metrics(
        hours: int = 24,
        endpoint: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get hourly API metrics."""
        from_ts = current_hour_timestamp() - (hours * 60 * 60 * 1000)

        conditions = ["hour_ts >= ?"]
        params: list[Any] = [from_ts]

        if endpoint:
            conditions.append("endpoint = ?")
            params.append(endpoint)

        where_sql = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT * FROM api_metrics_hourly
            {where_sql}
            ORDER BY hour_ts DESC
        """
        rows = await execute_query(query, tuple(params))
        return [dict(row) for row in rows]

    @staticmethod
    async def get_endpoint_summary(hours: int = 24) -> list[dict[str, Any]]:
        """Get summary metrics by endpoint."""
        from_ts = current_hour_timestamp() - (hours * 60 * 60 * 1000)

        query = """
            SELECT
                endpoint,
                method,
                SUM(request_count) as total_requests,
                SUM(success_count) as total_success,
                SUM(error_count) as total_errors,
                AVG(avg_latency_ms) as avg_latency,
                MAX(max_latency_ms) as max_latency,
                ROUND(100.0 * SUM(success_count) / SUM(request_count), 2) as success_rate
            FROM api_metrics_hourly
            WHERE hour_ts >= ?
            GROUP BY endpoint, method
            ORDER BY total_requests DESC
        """
        rows = await execute_query(query, (from_ts,))
        return [dict(row) for row in rows]


class UserSessionRepository:
    """Repository for user session tracking."""

    @staticmethod
    async def start_session(
        session_id: str,
        user_agent: str | None = None,
    ) -> None:
        """Start or update a user session."""
        ts = current_timestamp_ms()

        query = """
            INSERT INTO user_sessions (id, started_at, user_agent, is_active)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(id) DO UPDATE SET
                is_active = 1,
                last_action = 'session_resumed'
        """
        async with get_db() as conn:
            await conn.execute(query, (session_id, ts, user_agent))
            await conn.commit()

    @staticmethod
    async def update_session(
        session_id: str,
        page_url: str | None = None,
        action: str | None = None,
        is_error: bool = False,
        profile_started: bool = False,
        profile_stopped: bool = False,
    ) -> None:
        """Update session activity."""
        updates = ["last_action = ?"]
        params: list[Any] = [action]

        if page_url:
            updates.append("last_page = ?")
            updates.append("page_views = page_views + 1")
            params.append(page_url)

        if action:
            updates.append("actions_count = actions_count + 1")

        if is_error:
            updates.append("errors_count = errors_count + 1")

        if profile_started:
            updates.append("profiles_started = profiles_started + 1")

        if profile_stopped:
            updates.append("profiles_stopped = profiles_stopped + 1")

        query = f"""
            UPDATE user_sessions SET {', '.join(updates)}
            WHERE id = ?
        """
        params.append(session_id)

        await execute_write(query, tuple(params))

    @staticmethod
    async def end_session(session_id: str) -> None:
        """End a user session."""
        ts = current_timestamp_ms()

        query = """
            UPDATE user_sessions SET
                ended_at = ?,
                duration_seconds = (? - started_at) / 1000,
                is_active = 0
            WHERE id = ?
        """
        await execute_write(query, (ts, ts, session_id))

    @staticmethod
    async def get_active_sessions() -> list[dict[str, Any]]:
        """Get all active sessions."""
        query = "SELECT * FROM user_sessions WHERE is_active = 1 ORDER BY started_at DESC"
        rows = await execute_query(query, ())
        return [dict(row) for row in rows]

    @staticmethod
    async def get_session_stats(days: int = 7) -> dict[str, Any]:
        """Get session statistics."""
        from_ts = current_timestamp_ms() - (days * 24 * 60 * 60 * 1000)

        query = """
            SELECT
                COUNT(*) as total_sessions,
                COUNT(CASE WHEN is_active = 1 THEN 1 END) as active_sessions,
                AVG(duration_seconds) as avg_duration_seconds,
                AVG(page_views) as avg_page_views,
                AVG(actions_count) as avg_actions,
                SUM(errors_count) as total_errors,
                SUM(profiles_started) as total_profiles_started,
                SUM(profiles_stopped) as total_profiles_stopped
            FROM user_sessions
            WHERE started_at >= ?
        """
        rows = await execute_query(query, (from_ts,))
        return dict(rows[0]) if rows else {}


class FeatureUsageRepository:
    """Repository for feature usage tracking."""

    @staticmethod
    async def record_usage(
        feature_name: str,
        feature_category: str,
        action: str,
        profile_id: str | None = None,
        session_id: str | None = None,
        duration_ms: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> int:
        """Record feature usage."""
        ts = current_timestamp_ms()

        query = """
            INSERT INTO feature_usage (
                ts, feature_name, feature_category, action,
                profile_id, session_id, duration_ms, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        return await execute_insert(query, (
            ts, feature_name, feature_category, action,
            profile_id, session_id, duration_ms,
            json.dumps(details) if details else None,
        ))

    @staticmethod
    async def get_usage_stats(
        days: int = 7,
        feature_category: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get feature usage statistics."""
        from_ts = current_timestamp_ms() - (days * 24 * 60 * 60 * 1000)

        conditions = ["ts >= ?"]
        params: list[Any] = [from_ts]

        if feature_category:
            conditions.append("feature_category = ?")
            params.append(feature_category)

        where_sql = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT
                feature_name,
                feature_category,
                COUNT(*) as total_uses,
                COUNT(CASE WHEN action = 'success' THEN 1 END) as successes,
                COUNT(CASE WHEN action = 'failure' THEN 1 END) as failures,
                AVG(duration_ms) as avg_duration_ms,
                COUNT(DISTINCT profile_id) as unique_profiles,
                COUNT(DISTINCT session_id) as unique_sessions
            FROM feature_usage
            {where_sql}
            GROUP BY feature_name, feature_category
            ORDER BY total_uses DESC
        """
        rows = await execute_query(query, tuple(params))
        return [dict(row) for row in rows]

    @staticmethod
    async def get_popular_features(limit: int = 10) -> list[dict[str, Any]]:
        """Get most popular features."""
        query = """
            SELECT
                feature_name,
                feature_category,
                COUNT(*) as use_count
            FROM feature_usage
            WHERE ts >= ?
            GROUP BY feature_name, feature_category
            ORDER BY use_count DESC
            LIMIT ?
        """
        from_ts = current_timestamp_ms() - (30 * 24 * 60 * 60 * 1000)  # Last 30 days
        rows = await execute_query(query, (from_ts, limit))
        return [dict(row) for row in rows]
