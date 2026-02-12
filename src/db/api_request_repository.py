"""
API Request Log Repository

Provides functions to record and query API request logs.
"""

import json
from typing import Any, Optional

import structlog

from src.db.repository import get_connection

logger = structlog.get_logger(__name__)


class APIRequestRepository:
    """Repository for api_request_logs table."""

    @staticmethod
    async def record(
        method: str,
        endpoint: str,
        status_code: int,
        duration_ms: int,
        request_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        profile_id: Optional[str] = None,
        ts: Optional[int] = None,
        request_size: Optional[int] = None,
        response_size: Optional[int] = None,
        error_message: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> int:
        """
        Record an API request log entry.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: Request path/endpoint
            status_code: HTTP response status code
            duration_ms: Request duration in milliseconds
            request_id: Unique request ID
            correlation_id: Session correlation ID
            profile_id: Associated profile ID if any
            ts: Timestamp in milliseconds (defaults to current time)
            request_size: Request body size in bytes
            response_size: Response body size in bytes
            error_message: Error message if request failed
            details: Additional JSON details

        Returns:
            Row ID of inserted record
        """
        import time

        if ts is None:
            ts = int(time.time() * 1000)

        conn = await get_connection()
        cursor = await conn.execute(
            """
            INSERT INTO api_request_logs (
                ts, request_id, correlation_id, method, endpoint,
                profile_id, status_code, duration_ms, request_size,
                response_size, error_message, details_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts,
                request_id,
                correlation_id,
                method,
                endpoint,
                profile_id,
                status_code,
                duration_ms,
                request_size,
                response_size,
                error_message,
                json.dumps(details) if details else None,
            ),
        )
        await conn.commit()

        row_id = cursor.lastrowid
        logger.debug(
            "api_request_logged",
            row_id=row_id,
            method=method,
            endpoint=endpoint,
            status_code=status_code,
            duration_ms=duration_ms,
        )
        return row_id

    @staticmethod
    async def get_recent(
        limit: int = 100,
        endpoint: Optional[str] = None,
        method: Optional[str] = None,
        min_status: Optional[int] = None,
        max_status: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        """
        Get recent API request logs.

        Args:
            limit: Maximum number of records to return
            endpoint: Filter by endpoint pattern (LIKE match)
            method: Filter by HTTP method
            min_status: Minimum status code
            max_status: Maximum status code

        Returns:
            List of API request log records
        """
        conn = await get_connection()

        query = "SELECT * FROM api_request_logs WHERE 1=1"
        params = []

        if endpoint:
            query += " AND endpoint LIKE ?"
            params.append(f"%{endpoint}%")

        if method:
            query += " AND method = ?"
            params.append(method.upper())

        if min_status:
            query += " AND status_code >= ?"
            params.append(min_status)

        if max_status:
            query += " AND status_code <= ?"
            params.append(max_status)

        query += " ORDER BY ts DESC LIMIT ?"
        params.append(limit)

        cursor = await conn.execute(query, params)
        rows = await cursor.fetchall()

        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in rows]

    @staticmethod
    async def get_stats(hours: int = 24) -> dict[str, Any]:
        """
        Get API request statistics for the last N hours.

        Args:
            hours: Number of hours to look back

        Returns:
            Statistics dictionary
        """
        import time

        conn = await get_connection()
        cutoff = int((time.time() - hours * 3600) * 1000)

        # Total requests and errors
        cursor = await conn.execute(
            """
            SELECT
                COUNT(*) as total_requests,
                SUM(CASE WHEN status_code >= 400 THEN 1 ELSE 0 END) as error_count,
                AVG(duration_ms) as avg_duration_ms,
                MAX(duration_ms) as max_duration_ms
            FROM api_request_logs
            WHERE ts > ?
            """,
            (cutoff,),
        )
        row = await cursor.fetchone()

        # Requests by endpoint
        cursor = await conn.execute(
            """
            SELECT endpoint, method, COUNT(*) as count, AVG(duration_ms) as avg_ms
            FROM api_request_logs
            WHERE ts > ?
            GROUP BY endpoint, method
            ORDER BY count DESC
            LIMIT 20
            """,
            (cutoff,),
        )
        endpoints = await cursor.fetchall()

        return {
            "total_requests": row[0] or 0,
            "error_count": row[1] or 0,
            "avg_duration_ms": row[2] or 0,
            "max_duration_ms": row[3] or 0,
            "top_endpoints": [
                {"endpoint": e[0], "method": e[1], "count": e[2], "avg_ms": e[3]}
                for e in endpoints
            ],
        }
