"""
Logs and Audit Endpoints

Provides endpoints for querying engine logs, audit events, and run instances:
- Query engine logs with filtering (reads from engine.log JSONL file)
- Query audit events with filtering
- Query run instances (browser sessions) with filtering
- Export endpoints for CSV/JSONL formats

Implementation: Full implementation (no stubs)
"""

import csv
import io
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import structlog
from fastapi import APIRouter, Query, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.db.audit_repository import AuditRepository
from src.db.run_instance_repository import RunInstanceRepository

logger = structlog.get_logger(__name__)
router = APIRouter()


def get_log_file_path() -> Path:
    """Get the engine log file path."""
    if sys.platform == "win32":
        program_data = os.environ.get("ProgramData", "C:\\ProgramData")
        return Path(program_data) / "SuperBrowser" / "logs" / "engine.log"
    else:
        return Path.home() / ".superbrowser" / "logs" / "engine.log"


# ============================================================================
# Schemas
# ============================================================================


class LogEntry(BaseModel):
    """Log entry schema."""

    ts: int
    level: str
    service: str
    event: str
    run_id: str | None = None
    profile_id: str | None = None
    msg: str
    meta: dict[str, Any] | None = None


class LogsResponse(BaseModel):
    """Response for log queries."""

    logs: list[LogEntry]
    total: int
    has_more: bool
    parsed_lines: int = 0
    invalid_lines: int = 0


class AuditEvent(BaseModel):
    """Audit event schema."""

    id: str
    ts: int
    event_type: str
    actor: str
    profile_id: str | None = None
    details: dict[str, Any] | None = None


class AuditResponse(BaseModel):
    """Response for audit queries."""

    events: list[AuditEvent]
    total: int
    has_more: bool


class RunInstanceEntry(BaseModel):
    """Run instance entry schema."""

    id: str
    profile_id: str | None = None
    pid: int | None = None
    status: str
    start_ts: int | None = None
    end_ts: int | None = None
    log_path: str | None = None
    error_message: str | None = None


class RunInstancesResponse(BaseModel):
    """Response for run instance queries."""

    instances: list[RunInstanceEntry]
    total: int
    has_more: bool


class CleanupResponse(BaseModel):
    """Response for cleanup operations."""

    cleaned_count: int
    message: str


# ============================================================================
# Log File Reading Utilities
# ============================================================================


def parse_log_line(line: str) -> dict[str, Any] | None:
    """
    Parse a single JSONL log line safely.

    Returns None if the line is invalid or cannot be parsed.
    """
    line = line.strip()
    if not line:
        return None

    try:
        data = json.loads(line)
        if not isinstance(data, dict):
            return None
        return data
    except json.JSONDecodeError:
        return None


def log_entry_matches_filters(
    entry: dict[str, Any],
    level: str | None = None,
    service: str | None = None,
    profile_id: str | None = None,
    run_id: str | None = None,
    from_ts: int | None = None,
    to_ts: int | None = None,
    text_search: str | None = None,
) -> bool:
    """Check if a log entry matches the given filters."""
    # Level filter (case insensitive)
    if level:
        entry_level = entry.get("level", "").lower()
        if entry_level != level.lower():
            return False

    # Service filter
    if service:
        entry_service = entry.get("service", "")
        if service.lower() not in entry_service.lower():
            return False

    # Profile ID filter
    if profile_id:
        entry_profile = entry.get("profile_id", "")
        if not entry_profile or profile_id not in entry_profile:
            return False

    # Run ID filter
    if run_id:
        entry_run = entry.get("run_id", "")
        if not entry_run or run_id not in entry_run:
            return False

    # Timestamp filters (ts is in milliseconds)
    entry_ts = entry.get("ts", 0)
    if isinstance(entry_ts, int):
        # Convert from ms to seconds if needed for comparison
        entry_ts_sec = entry_ts // 1000 if entry_ts > 1e12 else entry_ts

        if from_ts is not None and entry_ts_sec < from_ts:
            return False
        if to_ts is not None and entry_ts_sec > to_ts:
            return False

    # Text search (search in event name and any string values)
    if text_search:
        search_lower = text_search.lower()
        found = False

        # Search in event
        if search_lower in str(entry.get("event", "")).lower():
            found = True

        # Search in all string values
        if not found:
            for value in entry.values():
                if isinstance(value, str) and search_lower in value.lower():
                    found = True
                    break

        if not found:
            return False

    return True


def dict_to_log_entry(data: dict[str, Any]) -> LogEntry:
    """Convert a raw log dict to a LogEntry model."""
    # Extract known fields
    ts = data.get("ts", 0)
    # Ensure ts is in seconds for consistency
    if isinstance(ts, int) and ts > 1e12:
        ts = ts // 1000

    level = data.get("level", "info")
    service = data.get("service", "engine")
    event = data.get("event", "")
    run_id = data.get("run_id")
    profile_id = data.get("profile_id")

    # Build message from event or other fields
    msg = event
    if not msg:
        msg = data.get("msg", "")
    if not msg:
        msg = str(data)

    # Build meta from remaining fields
    known_fields = {"ts", "level", "service", "event", "run_id", "profile_id", "msg"}
    meta = {k: v for k, v in data.items() if k not in known_fields}

    return LogEntry(
        ts=ts,
        level=level,
        service=service,
        event=event,
        run_id=run_id,
        profile_id=profile_id,
        msg=msg,
        meta=meta if meta else None,
    )


def read_log_file_with_filters(
    level: str | None = None,
    service: str | None = None,
    profile_id: str | None = None,
    run_id: str | None = None,
    from_ts: int | None = None,
    to_ts: int | None = None,
    text_search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[LogEntry], int, int, int]:
    """
    Read and filter log entries from the engine.log file.

    Returns: (entries, total_matching, parsed_lines, invalid_lines)
    """
    log_path = get_log_file_path()

    if not log_path.exists():
        logger.warning("log_file_not_found", path=str(log_path))
        return [], 0, 0, 0

    entries: list[LogEntry] = []
    total_matching = 0
    parsed_lines = 0
    invalid_lines = 0

    try:
        # Read file in reverse order for most recent first
        # For large files, we read in chunks from the end
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        # Process lines in reverse (most recent first)
        for line in reversed(lines):
            parsed = parse_log_line(line)

            if parsed is None:
                if line.strip():  # Only count non-empty invalid lines
                    invalid_lines += 1
                continue

            parsed_lines += 1

            # Apply filters
            if not log_entry_matches_filters(
                parsed,
                level=level,
                service=service,
                profile_id=profile_id,
                run_id=run_id,
                from_ts=from_ts,
                to_ts=to_ts,
                text_search=text_search,
            ):
                continue

            total_matching += 1

            # Apply pagination
            if total_matching <= offset:
                continue

            if len(entries) < limit:
                entries.append(dict_to_log_entry(parsed))

        return entries, total_matching, parsed_lines, invalid_lines

    except Exception as e:
        logger.error("log_file_read_error", error=str(e), path=str(log_path))
        return [], 0, 0, 0


# ============================================================================
# Endpoints
# ============================================================================


@router.get("/logs", response_model=LogsResponse)
async def query_logs(
    level: str | None = Query(default=None, description="Filter by log level (debug, info, warning, error)"),
    from_ts: int | None = Query(default=None, description="Start timestamp (unix epoch seconds)"),
    to_ts: int | None = Query(default=None, description="End timestamp (unix epoch seconds)"),
    service: str | None = Query(default=None, description="Filter by service name"),
    profile_id: str | None = Query(default=None, description="Filter by profile ID"),
    run_id: str | None = Query(default=None, description="Filter by run ID"),
    text_search: str | None = Query(default=None, description="Full-text search in log messages"),
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> LogsResponse:
    """
    Query engine logs with optional filtering.

    Reads from the engine.log JSONL file and applies filters.
    Results are returned in reverse chronological order (most recent first).

    Args:
        level: Filter by log level (DEBUG, INFO, WARNING, ERROR)
        from_ts: Start timestamp filter (unix epoch seconds)
        to_ts: End timestamp filter (unix epoch seconds)
        service: Filter by service name (partial match)
        profile_id: Filter by profile ID (partial match)
        run_id: Filter by run ID (partial match)
        text_search: Search in log event names and values
        limit: Maximum entries to return
        offset: Number of entries to skip

    Returns:
        LogsResponse: Matching log entries with metadata
    """
    entries, total, parsed_lines, invalid_lines = read_log_file_with_filters(
        level=level,
        service=service,
        profile_id=profile_id,
        run_id=run_id,
        from_ts=from_ts,
        to_ts=to_ts,
        text_search=text_search,
        limit=limit,
        offset=offset,
    )

    return LogsResponse(
        logs=entries,
        total=total,
        has_more=(offset + len(entries)) < total,
        parsed_lines=parsed_lines,
        invalid_lines=invalid_lines,
    )


@router.get("/logs/export")
async def export_logs(
    format: str = Query(default="jsonl", description="Export format: jsonl or csv"),
    level: str | None = Query(default=None, description="Filter by log level"),
    from_ts: int | None = Query(default=None, description="Start timestamp"),
    to_ts: int | None = Query(default=None, description="End timestamp"),
    service: str | None = Query(default=None, description="Filter by service"),
    profile_id: str | None = Query(default=None, description="Filter by profile ID"),
    run_id: str | None = Query(default=None, description="Filter by run ID"),
    text_search: str | None = Query(default=None, description="Full-text search"),
) -> StreamingResponse:
    """
    Export engine logs in JSONL or CSV format.

    No pagination limit - exports all matching entries.
    """
    # Get all matching entries (no limit)
    entries, _, _, _ = read_log_file_with_filters(
        level=level,
        service=service,
        profile_id=profile_id,
        run_id=run_id,
        from_ts=from_ts,
        to_ts=to_ts,
        text_search=text_search,
        limit=100000,  # High limit for export
        offset=0,
    )

    if format.lower() == "csv":
        # Generate CSV
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["timestamp", "level", "service", "event", "profile_id", "run_id", "message", "meta"])

        for entry in entries:
            writer.writerow([
                entry.ts,
                entry.level,
                entry.service,
                entry.event,
                entry.profile_id or "",
                entry.run_id or "",
                entry.msg,
                json.dumps(entry.meta) if entry.meta else "",
            ])

        content = output.getvalue()
        media_type = "text/csv"
        filename = "engine_logs.csv"
    else:
        # Generate JSONL
        lines = [json.dumps(entry.model_dump()) for entry in entries]
        content = "\n".join(lines)
        media_type = "application/x-ndjson"
        filename = "engine_logs.jsonl"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/audit", response_model=AuditResponse)
async def query_audit(
    profile_id: str | None = Query(default=None, description="Filter by profile ID"),
    event_type: str | None = Query(default=None, description="Filter by event type"),
    actor: str | None = Query(default=None, description="Filter by actor"),
    from_ts: int | None = Query(default=None, description="Start timestamp (unix epoch seconds)"),
    to_ts: int | None = Query(default=None, description="End timestamp (unix epoch seconds)"),
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> AuditResponse:
    """
    Query audit events with optional filtering.

    Args:
        profile_id: Filter by profile ID
        event_type: Filter by event type
        actor: Filter by actor (cli, api, user, system)
        from_ts: Start timestamp filter (unix epoch seconds)
        to_ts: End timestamp filter (unix epoch seconds)
        limit: Maximum entries to return
        offset: Number of entries to skip

    Returns:
        AuditResponse: Matching audit events
    """
    events, total = await AuditRepository.get_all(
        limit=limit,
        offset=offset,
        event_type=event_type,
        profile_id=profile_id,
        actor=actor,
        from_ts=from_ts,
        to_ts=to_ts,
    )

    # Convert to response format
    audit_events = [
        AuditEvent(
            id=e["id"],
            ts=e["ts"],
            event_type=e["event_type"],
            actor=e["actor"],
            profile_id=e.get("profile_id"),
            details=e.get("details"),
        )
        for e in events
    ]

    return AuditResponse(
        events=audit_events,
        total=total,
        has_more=(offset + len(events)) < total,
    )


@router.get("/audit/export")
async def export_audit(
    format: str = Query(default="jsonl", description="Export format: jsonl or csv"),
    profile_id: str | None = Query(default=None, description="Filter by profile ID"),
    event_type: str | None = Query(default=None, description="Filter by event type"),
    actor: str | None = Query(default=None, description="Filter by actor"),
    from_ts: int | None = Query(default=None, description="Start timestamp"),
    to_ts: int | None = Query(default=None, description="End timestamp"),
) -> StreamingResponse:
    """
    Export audit events in JSONL or CSV format.
    """
    events, _ = await AuditRepository.get_all(
        limit=100000,  # High limit for export
        offset=0,
        event_type=event_type,
        profile_id=profile_id,
        actor=actor,
        from_ts=from_ts,
        to_ts=to_ts,
    )

    if format.lower() == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "timestamp", "event_type", "actor", "profile_id", "details"])

        for e in events:
            writer.writerow([
                e["id"],
                e["ts"],
                e["event_type"],
                e["actor"],
                e.get("profile_id", ""),
                json.dumps(e.get("details", {})),
            ])

        content = output.getvalue()
        media_type = "text/csv"
        filename = "audit_events.csv"
    else:
        lines = [json.dumps(e) for e in events]
        content = "\n".join(lines)
        media_type = "application/x-ndjson"
        filename = "audit_events.jsonl"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/runs", response_model=RunInstancesResponse)
async def query_run_instances(
    profile_id: str | None = Query(default=None, description="Filter by profile ID"),
    status: str | None = Query(default=None, description="Filter by status (STARTING, RUNNING, STOPPED, FAILED)"),
    limit: int = Query(default=100, le=1000, ge=1),
    offset: int = Query(default=0, ge=0),
) -> RunInstancesResponse:
    """
    Query run instances (browser sessions) with optional filtering.

    Args:
        profile_id: Filter by profile ID
        status: Filter by status (STARTING, RUNNING, STOPPED, FAILED)
        limit: Maximum entries to return
        offset: Number of entries to skip

    Returns:
        RunInstancesResponse: Matching run instances
    """
    instances, total = await RunInstanceRepository.get_all(
        limit=limit,
        offset=offset,
        profile_id=profile_id,
        status=status,
    )

    run_entries = [
        RunInstanceEntry(
            id=inst.id,
            profile_id=inst.profile_id,
            pid=inst.pid,
            status=inst.status,
            start_ts=inst.start_ts,
            end_ts=inst.end_ts,
            log_path=inst.log_path,
            error_message=inst.error_message,
        )
        for inst in instances
    ]

    return RunInstancesResponse(
        instances=run_entries,
        total=total,
        has_more=(offset + len(instances)) < total,
    )


@router.get("/runs/export")
async def export_run_instances(
    format: str = Query(default="jsonl", description="Export format: jsonl or csv"),
    profile_id: str | None = Query(default=None, description="Filter by profile ID"),
    status: str | None = Query(default=None, description="Filter by status"),
) -> StreamingResponse:
    """
    Export run instances in JSONL or CSV format.
    """
    instances, _ = await RunInstanceRepository.get_all(
        limit=100000,
        offset=0,
        profile_id=profile_id,
        status=status,
    )

    if format.lower() == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "profile_id", "pid", "status", "start_ts", "end_ts", "log_path", "error_message"])

        for inst in instances:
            writer.writerow([
                inst.id,
                inst.profile_id or "",
                inst.pid or "",
                inst.status,
                inst.start_ts or "",
                inst.end_ts or "",
                inst.log_path or "",
                inst.error_message or "",
            ])

        content = output.getvalue()
        media_type = "text/csv"
        filename = "run_instances.csv"
    else:
        lines = [json.dumps({
            "id": inst.id,
            "profile_id": inst.profile_id,
            "pid": inst.pid,
            "status": inst.status,
            "start_ts": inst.start_ts,
            "end_ts": inst.end_ts,
            "log_path": inst.log_path,
            "error_message": inst.error_message,
        }) for inst in instances]
        content = "\n".join(lines)
        media_type = "application/x-ndjson"
        filename = "run_instances.jsonl"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post("/runs/cleanup", response_model=CleanupResponse)
async def cleanup_stale_runs(
    stale_threshold_hours: int = Query(default=1, ge=1, le=168, description="Hours before considering a run stale"),
) -> CleanupResponse:
    """
    Cleanup stale run instances that are stuck in STARTING or RUNNING status.

    Marks run instances as FAILED if they have been in STARTING/RUNNING status
    for longer than the specified threshold without updating.

    Args:
        stale_threshold_hours: Number of hours before a run is considered stale (default: 1, max: 168/1 week)

    Returns:
        CleanupResponse: Number of instances cleaned up
    """
    stale_threshold_seconds = stale_threshold_hours * 3600

    cleaned_count = await RunInstanceRepository.cleanup_stale_instances(
        stale_threshold_seconds=stale_threshold_seconds,
    )

    logger.info(
        "stale_runs_cleanup",
        cleaned_count=cleaned_count,
        threshold_hours=stale_threshold_hours,
    )

    return CleanupResponse(
        cleaned_count=cleaned_count,
        message=f"Cleaned up {cleaned_count} stale run instance(s) older than {stale_threshold_hours} hour(s)",
    )
