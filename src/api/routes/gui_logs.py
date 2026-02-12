"""
GUI Logs Endpoints

Provides endpoints for receiving and querying frontend GUI logs:
- Console errors
- Unhandled exceptions
- Network errors
- CSP violations
"""

from typing import Any

import structlog
from fastapi import APIRouter, Query
from pydantic import BaseModel

from src.db.gui_logs_repository import GUILogsRepository

logger = structlog.get_logger(__name__)
router = APIRouter()


# ============================================================================
# Schemas
# ============================================================================


class GUILogEntry(BaseModel):
    """GUI log entry for submission."""

    level: str  # error, warn, info, debug
    source: str  # console, error, unhandledrejection, network, csp, user_action, api, performance, component
    message: str
    stack_trace: str | None = None
    url: str | None = None
    line_number: int | None = None
    column_number: int | None = None
    user_agent: str | None = None
    details: dict[str, Any] | None = None
    # Enhanced fields for better error tracking
    correlation_id: str | None = None
    error_category: str | None = None  # network, validation, auth, runtime, memory, render, state, navigation, resource, unknown
    error_severity: str | None = None  # critical, high, medium, low, info
    user_action: str | None = None  # click, navigation, form_submit, etc.
    component_name: str | None = None
    profile_id: str | None = None
    request_id: str | None = None
    duration_ms: int | None = None
    resolution_hint: str | None = None


class GUILogBatch(BaseModel):
    """Batch of GUI log entries."""

    logs: list[GUILogEntry]


class GUILogResponse(BaseModel):
    """Response for a single GUI log entry."""

    id: int
    ts: int
    level: str
    source: str
    message: str
    stack_trace: str | None = None
    url: str | None = None
    line_number: int | None = None
    column_number: int | None = None
    user_agent: str | None = None
    details: dict[str, Any] | None = None
    # Enhanced fields
    correlation_id: str | None = None
    error_category: str | None = None
    error_severity: str | None = None
    user_action: str | None = None
    component_name: str | None = None
    profile_id: str | None = None
    request_id: str | None = None
    duration_ms: int | None = None
    resolution_hint: str | None = None


class GUILogsListResponse(BaseModel):
    """Response for GUI logs list."""

    logs: list[GUILogResponse]
    total: int
    has_more: bool


class GUILogsSummary(BaseModel):
    """Summary of GUI logs."""

    total: int
    recent_hour: int
    by_level: dict[str, int]
    by_source: dict[str, int]
    by_category: dict[str, int] | None = None
    by_severity: dict[str, int] | None = None
    unresolved_errors: int | None = None
    most_common_errors: list[dict[str, Any]] | None = None


# ============================================================================
# Endpoints
# ============================================================================


@router.post("/gui-logs", response_model=dict[str, Any])
async def submit_gui_log(entry: GUILogEntry) -> dict[str, Any]:
    """
    Submit a single GUI log entry.

    This endpoint receives frontend errors, warnings, and other logs
    from the GUI application.
    """
    row_id = await GUILogsRepository.add_log(
        level=entry.level,
        source=entry.source,
        message=entry.message,
        stack_trace=entry.stack_trace,
        url=entry.url,
        line_number=entry.line_number,
        column_number=entry.column_number,
        user_agent=entry.user_agent,
        details=entry.details,
    )

    return {"id": row_id, "status": "logged"}


@router.post("/gui-logs/batch", response_model=dict[str, Any])
async def submit_gui_logs_batch(batch: GUILogBatch) -> dict[str, Any]:
    """
    Submit multiple GUI log entries in batch.

    Useful for buffered log submission to reduce API calls.
    """
    count = await GUILogsRepository.add_batch(
        [log.model_dump() for log in batch.logs]
    )

    return {"logged": count, "total": len(batch.logs)}


@router.get("/gui-logs", response_model=GUILogsListResponse)
async def get_gui_logs(
    level: str | None = Query(default=None, description="Filter by level: error, warn, info, debug"),
    source: str | None = Query(default=None, description="Filter by source: console, error, unhandledrejection, network, csp"),
    from_ts: int | None = Query(default=None, description="From timestamp (ms)"),
    to_ts: int | None = Query(default=None, description="To timestamp (ms)"),
    text_search: str | None = Query(default=None, description="Search in message"),
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> GUILogsListResponse:
    """
    Get GUI logs with optional filtering.
    """
    logs, total = await GUILogsRepository.get_logs(
        level=level,
        source=source,
        from_ts=from_ts,
        to_ts=to_ts,
        text_search=text_search,
        limit=limit,
        offset=offset,
    )

    entries = [GUILogResponse(**log) for log in logs]

    return GUILogsListResponse(
        logs=entries,
        total=total,
        has_more=(offset + len(entries)) < total,
    )


@router.get("/gui-logs/summary", response_model=GUILogsSummary)
async def get_gui_logs_summary() -> GUILogsSummary:
    """
    Get summary statistics for GUI logs.
    """
    summary = await GUILogsRepository.get_summary()
    return GUILogsSummary(**summary)


@router.post("/gui-logs/cleanup", response_model=dict[str, Any])
async def cleanup_gui_logs(
    retention_days: int = Query(default=7, ge=1, le=90, description="Days to retain"),
) -> dict[str, Any]:
    """
    Delete GUI logs older than retention period.
    """
    deleted = await GUILogsRepository.delete_old_logs(retention_days=retention_days)

    return {
        "deleted_count": deleted,
        "message": f"Deleted {deleted} GUI log entries older than {retention_days} days",
    }


@router.delete("/gui-logs", response_model=dict[str, Any])
async def clear_gui_logs() -> dict[str, Any]:
    """
    Clear all GUI logs.
    """
    deleted = await GUILogsRepository.clear_all()

    return {
        "deleted_count": deleted,
        "message": f"Deleted all {deleted} GUI log entries",
    }


# ============================================================================
# Enhanced Error Analysis Endpoints
# ============================================================================


class ErrorSummaryResponse(BaseModel):
    """Response for error summary."""

    id: int
    error_hash: str
    error_category: str
    error_severity: str
    first_message: str
    resolution_hint: str | None
    occurrence_count: int
    first_seen: int
    last_seen: int
    last_correlation_id: str | None
    last_profile_id: str | None
    is_resolved: bool
    resolved_at: int | None
    resolution_notes: str | None
    affected_components: list[str] | None
    affected_urls: list[str] | None


class ErrorSummariesListResponse(BaseModel):
    """Response for error summaries list."""

    summaries: list[ErrorSummaryResponse]
    total: int
    unresolved_count: int
    critical_count: int


@router.get("/gui-logs/errors", response_model=ErrorSummariesListResponse)
async def get_error_summaries(
    category: str | None = Query(default=None, description="Filter by error category"),
    severity: str | None = Query(default=None, description="Filter by severity"),
    is_resolved: bool | None = Query(default=None, description="Filter by resolution status"),
    limit: int = Query(default=50, le=500, ge=1),
    offset: int = Query(default=0, ge=0),
) -> ErrorSummariesListResponse:
    """
    Get error summaries for pattern analysis.

    Returns aggregated error patterns with counts and resolution hints.
    """
    summaries, total, unresolved, critical = await GUILogsRepository.get_error_summaries(
        category=category,
        severity=severity,
        is_resolved=is_resolved,
        limit=limit,
        offset=offset,
    )

    return ErrorSummariesListResponse(
        summaries=[ErrorSummaryResponse(**s) for s in summaries],
        total=total,
        unresolved_count=unresolved,
        critical_count=critical,
    )


class ResolveErrorRequest(BaseModel):
    """Request to mark error as resolved."""

    resolution_notes: str | None = None


@router.post("/gui-logs/errors/{error_hash}/resolve", response_model=dict[str, Any])
async def resolve_error(error_hash: str, request: ResolveErrorRequest) -> dict[str, Any]:
    """
    Mark an error pattern as resolved.

    This helps track which errors have been addressed.
    """
    success = await GUILogsRepository.mark_error_resolved(
        error_hash=error_hash,
        resolution_notes=request.resolution_notes,
    )

    if not success:
        return {"success": False, "message": "Error pattern not found"}

    return {"success": True, "message": "Error marked as resolved"}


@router.get("/gui-logs/correlation/{correlation_id}", response_model=GUILogsListResponse)
async def get_logs_by_correlation(
    correlation_id: str,
    limit: int = Query(default=100, le=500, ge=1),
) -> GUILogsListResponse:
    """
    Get all logs for a specific correlation ID.

    Useful for tracing a complete user session or request chain.
    """
    logs, total = await GUILogsRepository.get_by_correlation_id(
        correlation_id=correlation_id,
        limit=limit,
    )

    entries = [GUILogResponse(**log) for log in logs]

    return GUILogsListResponse(
        logs=entries,
        total=total,
        has_more=len(entries) < total,
    )


@router.get("/gui-logs/profile/{profile_id}", response_model=GUILogsListResponse)
async def get_logs_by_profile(
    profile_id: str,
    level: str | None = Query(default=None, description="Filter by level"),
    limit: int = Query(default=100, le=500, ge=1),
    offset: int = Query(default=0, ge=0),
) -> GUILogsListResponse:
    """
    Get all logs related to a specific profile.

    Useful for debugging profile-specific issues.
    """
    logs, total = await GUILogsRepository.get_by_profile_id(
        profile_id=profile_id,
        level=level,
        limit=limit,
        offset=offset,
    )

    entries = [GUILogResponse(**log) for log in logs]

    return GUILogsListResponse(
        logs=entries,
        total=total,
        has_more=(offset + len(entries)) < total,
    )
