"""
Browser Logs Endpoints

Provides endpoints for querying browser DevTools logs:
- Console logs (log, info, warn, error, debug)
- Network requests and responses
- Page errors (uncaught exceptions)
- Navigation events
"""

import csv
import io
import json
from typing import Any

import structlog
from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.db.browser_logs_repository import BrowserLogsRepository

logger = structlog.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Schemas
# ============================================================================


class BrowserLogEntry(BaseModel):
    """Browser log entry schema."""

    id: int
    run_id: str
    profile_id: str | None = None
    ts: int
    log_type: str  # console, network, error, navigation, request, response
    level: str | None = None
    message: str | None = None
    url: str | None = None
    method: str | None = None
    status_code: int | None = None
    resource_type: str | None = None
    duration_ms: int | None = None
    size_bytes: int | None = None
    details: dict[str, Any] | None = None


class BrowserLogsResponse(BaseModel):
    """Response for browser log queries."""

    logs: list[BrowserLogEntry]
    total: int
    has_more: bool


class NetworkSummary(BaseModel):
    """Network activity summary."""

    total_requests: int
    completed: int
    failed: int
    total_bytes: int
    avg_duration_ms: float
    error_responses: int


class ConsoleSummary(BaseModel):
    """Console log summary."""

    log: int
    info: int
    warn: int
    error: int
    debug: int


class BrowserLogsSummaryResponse(BaseModel):
    """Summary response for browser logs."""

    run_id: str
    network: NetworkSummary
    console: ConsoleSummary


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/browser-logs/run/{run_id}", response_model=BrowserLogsResponse)
async def get_browser_logs_by_run(
    run_id: str,
    log_type: str | None = Query(default=None, description="Filter by type: console, request, response, error, navigation, network"),
    level: str | None = Query(default=None, description="Filter by level for console logs: log, info, warn, error, debug"),
    limit: int = Query(default=500, le=2000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> BrowserLogsResponse:
    """
    Get browser logs for a specific run instance.

    Args:
        run_id: Run instance ID
        log_type: Filter by log type (console, request, response, error, navigation, network)
        level: Filter by level for console logs (log, info, warn, error, debug)
        limit: Maximum entries to return
        offset: Number of entries to skip

    Returns:
        BrowserLogsResponse: Browser log entries
    """
    logs, total = await BrowserLogsRepository.get_logs_by_run(
        run_id=run_id,
        log_type=log_type,
        level=level,
        limit=limit,
        offset=offset,
    )

    entries = [
        BrowserLogEntry(
            id=log["id"],
            run_id=log["run_id"],
            profile_id=log.get("profile_id"),
            ts=log["ts"],
            log_type=log["log_type"],
            level=log.get("level"),
            message=log.get("message"),
            url=log.get("url"),
            method=log.get("method"),
            status_code=log.get("status_code"),
            resource_type=log.get("resource_type"),
            duration_ms=log.get("duration_ms"),
            size_bytes=log.get("size_bytes"),
            details=log.get("details"),
        )
        for log in logs
    ]

    return BrowserLogsResponse(
        logs=entries,
        total=total,
        has_more=(offset + len(entries)) < total,
    )


@router.get("/browser-logs/profile/{profile_id}", response_model=BrowserLogsResponse)
async def get_browser_logs_by_profile(
    profile_id: str,
    log_type: str | None = Query(default=None, description="Filter by type"),
    level: str | None = Query(default=None, description="Filter by level"),
    limit: int = Query(default=500, le=2000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> BrowserLogsResponse:
    """
    Get browser logs for a profile (across all runs).

    Args:
        profile_id: Profile ID
        log_type: Filter by log type
        level: Filter by level
        limit: Maximum entries
        offset: Skip count

    Returns:
        BrowserLogsResponse: Browser log entries
    """
    logs, total = await BrowserLogsRepository.get_logs_by_profile(
        profile_id=profile_id,
        log_type=log_type,
        level=level,
        limit=limit,
        offset=offset,
    )

    entries = [
        BrowserLogEntry(
            id=log["id"],
            run_id=log["run_id"],
            profile_id=log.get("profile_id"),
            ts=log["ts"],
            log_type=log["log_type"],
            level=log.get("level"),
            message=log.get("message"),
            url=log.get("url"),
            method=log.get("method"),
            status_code=log.get("status_code"),
            resource_type=log.get("resource_type"),
            duration_ms=log.get("duration_ms"),
            size_bytes=log.get("size_bytes"),
            details=log.get("details"),
        )
        for log in logs
    ]

    return BrowserLogsResponse(
        logs=entries,
        total=total,
        has_more=(offset + len(entries)) < total,
    )


@router.get("/browser-logs/run/{run_id}/summary", response_model=BrowserLogsSummaryResponse)
async def get_browser_logs_summary(run_id: str) -> BrowserLogsSummaryResponse:
    """
    Get summary statistics for browser logs of a run.

    Args:
        run_id: Run instance ID

    Returns:
        Summary with network and console statistics
    """
    network_summary = await BrowserLogsRepository.get_network_summary(run_id)
    console_summary = await BrowserLogsRepository.get_console_summary(run_id)

    return BrowserLogsSummaryResponse(
        run_id=run_id,
        network=NetworkSummary(**network_summary),
        console=ConsoleSummary(**console_summary),
    )


@router.get("/browser-logs/run/{run_id}/export")
async def export_browser_logs(
    run_id: str,
    format: str = Query(default="jsonl", description="Export format: jsonl or csv"),
    log_type: str | None = Query(default=None, description="Filter by type"),
    level: str | None = Query(default=None, description="Filter by level"),
) -> StreamingResponse:
    """
    Export browser logs for a run in JSONL or CSV format.
    """
    logs, _ = await BrowserLogsRepository.get_logs_by_run(
        run_id=run_id,
        log_type=log_type,
        level=level,
        limit=100000,
        offset=0,
    )

    if format.lower() == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "id", "timestamp", "type", "level", "url", "method",
            "status", "resource_type", "duration_ms", "size_bytes", "message", "details"
        ])

        for log in logs:
            writer.writerow([
                log["id"],
                log["ts"],
                log["log_type"],
                log.get("level", ""),
                log.get("url", ""),
                log.get("method", ""),
                log.get("status_code", ""),
                log.get("resource_type", ""),
                log.get("duration_ms", ""),
                log.get("size_bytes", ""),
                log.get("message", ""),
                json.dumps(log.get("details", {})),
            ])

        content = output.getvalue()
        media_type = "text/csv"
        filename = f"browser_logs_{run_id[:8]}.csv"
    else:
        lines = [json.dumps(log) for log in logs]
        content = "\n".join(lines)
        media_type = "application/x-ndjson"
        filename = f"browser_logs_{run_id[:8]}.jsonl"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.delete("/browser-logs/run/{run_id}")
async def delete_browser_logs(run_id: str) -> dict[str, Any]:
    """
    Delete all browser logs for a run.

    Args:
        run_id: Run instance ID

    Returns:
        Deletion result
    """
    deleted = await BrowserLogsRepository.delete_logs_for_run(run_id)

    logger.info(
        "browser_logs_deleted",
        run_id=run_id,
        deleted_count=deleted,
    )

    return {
        "deleted_count": deleted,
        "message": f"Deleted {deleted} browser log entries for run {run_id[:8]}",
    }


@router.post("/browser-logs/cleanup")
async def cleanup_old_browser_logs(
    retention_days: int = Query(default=7, ge=1, le=90, description="Days to retain logs"),
) -> dict[str, Any]:
    """
    Cleanup browser logs older than retention period.

    Args:
        retention_days: Number of days to retain (default: 7, max: 90)

    Returns:
        Cleanup result
    """
    deleted = await BrowserLogsRepository.delete_old_logs(retention_days=retention_days)

    return {
        "deleted_count": deleted,
        "message": f"Deleted {deleted} browser log entries older than {retention_days} days",
    }
