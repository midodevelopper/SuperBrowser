"""
Error Aggregation Job

Scans gui_logs for errors, normalizes messages, computes hashes,
and maintains the error_summaries table with aggregated counts.

Usage:
    python -m src.jobs.aggregate_errors [--dry-run] [--since-hours N]
"""

import argparse
import asyncio
import hashlib
import json
import re
import time
from collections import defaultdict
from typing import Any, Optional

import structlog

logger = structlog.get_logger(__name__)

# Normalization patterns
UUID_PATTERN = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
    re.IGNORECASE
)
NUMBER_PATTERN = re.compile(r'\b\d+\b')
PORT_PATTERN = re.compile(r':\d+')
PATH_NUMBER_PATTERN = re.compile(r'/\d+')

# Error categorization patterns (order matters - more specific patterns first)
ERROR_PATTERNS = {
    "validation": [
        # Profile state errors
        r"profile.*not.*running", r"PROFILE_NOT_RUNNING",
        r"profile.*locked", r"PROFILE_LOCKED",
        r"profile.*already.*running", r"PROFILE_ALREADY_RUNNING",
        r"failed.*to.*stop.*profile", r"failed.*to.*export.*cookie",
        r"failed.*to.*export.*session",
        # API Error with 400 status (profile state issues)
        r"api\s*error:.*\/stop.*-?\s*400", r"api\s*error:.*\/cookie.*-?\s*400",
        r"api\s*error:.*\/session.*-?\s*400", r"api\s*error:.*\/export.*-?\s*400",
        r"api\s*error:.*-?\s*400", r"status.*code.*400",
        # General validation
        r"invalid", r"required", r"missing", r"format", r"type.*error", r"409", r"conflict",
    ],
    "network": [
        r"xmlhttprequest.*localhost", r"network", r"fetch", r"xhr", r"http",
        r"connection", r"timeout", r"econnrefused", r"enotfound", r"cors",
        r"socket", r"dns",
        # Slow API (performance warning, low severity)
        r"slow\s*api",
        # CSP violations
        r"csp.*violation", r"content.*security.*policy",
    ],
    "auth": [r"auth", r"token", r"unauthorized", r"forbidden", r"401", r"403"],
    "runtime": [r"exception", r"crash", r"abnormal.*termination", r"uncaught", r"unhandled"],
    "memory": [r"memory", r"heap", r"allocation", r"oom", r"out of memory", r"leak"],
    "render": [r"render", r"component", r"react", r"dom", r"hydration", r"layout"],
}

SEVERITY_KEYWORDS = {
    "critical": [r"crash", r"fatal", r"oom", r"unhandled.*reject", r"uncaught.*error", r"500"],
    "high": [r"exception", r"unauthorized", r"forbidden", r"abnormal.*termination"],
    "medium": [r"warning", r"timeout", r"retry", r"deprecated", r"404", r"409"],
    "low": [
        r"profile.*not.*running", r"PROFILE_NOT_RUNNING", r"status.*code.*400",
        r"api\s*error:.*-?\s*400", r"slow\s*api", r"csp.*violation",
        r"info", r"notice", r"debug",
    ],
}


def normalize_message(message: str, max_length: int = 500) -> str:
    """
    Normalize error message for deduplication.

    Algorithm:
    1. Convert to lowercase
    2. Replace UUIDs with <uuid>
    3. Replace numbers with <n>
    4. Truncate to max_length
    """
    if not message:
        return ""

    normalized = message.lower()
    normalized = UUID_PATTERN.sub('<uuid>', normalized)
    normalized = NUMBER_PATTERN.sub('<n>', normalized)
    normalized = PORT_PATTERN.sub(':<n>', normalized)
    normalized = PATH_NUMBER_PATTERN.sub('/<n>', normalized)

    if len(normalized) > max_length:
        normalized = normalized[:max_length]

    return normalized.strip()


def compute_error_hash(normalized_message: str) -> str:
    """Compute MD5 hash (first 16 hex chars) of normalized message."""
    if not normalized_message:
        return "0" * 16
    md5_hash = hashlib.md5(normalized_message.encode('utf-8'))
    return md5_hash.hexdigest()[:16]


def categorize_error(message: str) -> str:
    """Determine error category based on pattern matching."""
    message_lower = message.lower() if message else ""

    for category, patterns in ERROR_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return category

    return "unknown"


def determine_severity(message: str, level: Optional[str] = None) -> str:
    """Determine error severity based on log level and message patterns."""
    if level:
        level_lower = level.lower()
        if level_lower in ["critical", "fatal"]:
            return "critical"
        elif level_lower == "error":
            return "high"
        elif level_lower in ["warning", "warn"]:
            return "medium"
        elif level_lower in ["info", "debug"]:
            return "low"

    message_lower = message.lower() if message else ""
    for severity, patterns in SEVERITY_KEYWORDS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return severity

    return "medium"


def get_resolution_hint(category: str, message: str) -> str:
    """Get a resolution hint based on error category."""
    hints = {
        "network": "Check backend server status and network connectivity",
        "validation": "Check input data format and required fields",
        "auth": "Verify authentication token and permissions",
        "runtime": "Check for null/undefined values and type errors",
        "memory": "Reduce memory usage or restart the application",
        "render": "Check component props and state for issues",
        "unknown": "Review error details and check console logs",
    }
    return hints.get(category, hints["unknown"])


async def aggregate_errors(
    since_hours: Optional[int] = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Aggregate errors from gui_logs into error_summaries.

    Args:
        since_hours: Only process logs from the last N hours (None = all)
        dry_run: If True, don't write to database

    Returns:
        Statistics about the aggregation run
    """
    from src.db.repository import get_connection

    conn = await get_connection()

    # Calculate cutoff timestamp
    if since_hours:
        cutoff_ms = int((time.time() - since_hours * 3600) * 1000)
        time_filter = f"AND ts > {cutoff_ms}"
    else:
        time_filter = ""
        cutoff_ms = 0

    logger.info(
        "aggregation_starting",
        since_hours=since_hours,
        cutoff_ms=cutoff_ms,
        dry_run=dry_run,
    )

    # Fetch all error logs
    cursor = await conn.execute(f"""
        SELECT id, ts, level, source, message, stack_trace,
               correlation_id, profile_id, url, component_name
        FROM gui_logs
        WHERE level IN ('error', 'warn', 'warning')
        {time_filter}
        ORDER BY ts ASC
    """)
    rows = await cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    logs = [dict(zip(columns, row)) for row in rows]

    logger.info("logs_fetched", count=len(logs))

    # Aggregate by normalized hash
    aggregated = defaultdict(lambda: {
        "first_message": None,
        "count": 0,
        "first_seen": None,
        "last_seen": None,
        "category": None,
        "severity": None,
        "hint": None,
        "last_correlation_id": None,
        "last_profile_id": None,
        "affected_urls": set(),
        "affected_components": set(),
    })

    for log in logs:
        message = log.get("message") or ""
        if not message:
            continue

        normalized = normalize_message(message)
        error_hash = compute_error_hash(normalized)

        entry = aggregated[error_hash]
        entry["count"] += 1

        ts = log.get("ts")
        if entry["first_seen"] is None or (ts and ts < entry["first_seen"]):
            entry["first_seen"] = ts
            entry["first_message"] = message[:2000]  # Keep original for display

        if entry["last_seen"] is None or (ts and ts > entry["last_seen"]):
            entry["last_seen"] = ts
            entry["last_correlation_id"] = log.get("correlation_id")
            entry["last_profile_id"] = log.get("profile_id")

        if entry["category"] is None:
            entry["category"] = categorize_error(message)
            entry["severity"] = determine_severity(message, log.get("level"))
            entry["hint"] = get_resolution_hint(entry["category"], message)

        if log.get("url"):
            entry["affected_urls"].add(log["url"])
        if log.get("component_name"):
            entry["affected_components"].add(log["component_name"])

    logger.info("aggregation_computed", unique_hashes=len(aggregated))

    # Update error_summaries table
    stats = {
        "logs_processed": len(logs),
        "unique_hashes": len(aggregated),
        "inserted": 0,
        "updated": 0,
        "unchanged": 0,
    }

    if not dry_run:
        for error_hash, data in aggregated.items():
            # Check if exists
            cursor = await conn.execute(
                "SELECT id, occurrence_count FROM error_summaries WHERE error_hash = ?",
                (error_hash,)
            )
            existing = await cursor.fetchone()

            affected_urls = json.dumps(list(data["affected_urls"])[:20])
            affected_components = json.dumps(list(data["affected_components"])[:20])

            if existing:
                # Update existing
                await conn.execute(
                    """
                    UPDATE error_summaries SET
                        occurrence_count = ?,
                        first_seen = MIN(first_seen, ?),
                        last_seen = MAX(last_seen, ?),
                        last_correlation_id = ?,
                        last_profile_id = ?,
                        affected_urls = ?,
                        affected_components = ?
                    WHERE error_hash = ?
                    """,
                    (
                        data["count"],
                        data["first_seen"],
                        data["last_seen"],
                        data["last_correlation_id"],
                        data["last_profile_id"],
                        affected_urls,
                        affected_components,
                        error_hash,
                    )
                )
                if existing[1] != data["count"]:
                    stats["updated"] += 1
                else:
                    stats["unchanged"] += 1
            else:
                # Insert new
                await conn.execute(
                    """
                    INSERT INTO error_summaries (
                        error_hash, error_category, error_severity, first_message,
                        resolution_hint, occurrence_count, first_seen, last_seen,
                        last_correlation_id, last_profile_id, is_resolved,
                        affected_urls, affected_components
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (
                        error_hash,
                        data["category"],
                        data["severity"],
                        data["first_message"],
                        data["hint"],
                        data["count"],
                        data["first_seen"],
                        data["last_seen"],
                        data["last_correlation_id"],
                        data["last_profile_id"],
                        affected_urls,
                        affected_components,
                    )
                )
                stats["inserted"] += 1

        await conn.commit()

    logger.info("aggregation_complete", **stats)
    return stats


async def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Aggregate errors from gui_logs")
    parser.add_argument("--since-hours", type=int, help="Only process logs from last N hours")
    parser.add_argument("--dry-run", action="store_true", help="Don't write to database")
    args = parser.parse_args()

    # Initialize logging
    import logging
    logging.basicConfig(level=logging.INFO)

    stats = await aggregate_errors(
        since_hours=args.since_hours,
        dry_run=args.dry_run,
    )

    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
