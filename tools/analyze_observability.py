"""
Observability System Analysis Tool

Analyzes the SQLite database to:
- Gather table statistics
- Normalize and deduplicate errors
- Compare error_summaries with gui_logs
- Build incident timelines
- Produce consolidated reports
"""

import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# Database path
DB_PATH = r"C:\ProgramData\SuperBrowser\data\superbrowser.sqlite"
OUT_DIR = Path(r"G:\My Drive\Super Browser\super-browser\out")
PROFILES_DIR = Path(r"C:\ProgramData\SuperBrowser\profiles")

# Error categorization patterns from documentation
ERROR_PATTERNS = {
    "network": [
        r"network", r"fetch", r"xhr", r"http", r"connection", r"timeout",
        r"econnrefused", r"enotfound", r"cors", r"socket", r"dns"
    ],
    "validation": [
        r"invalid", r"required", r"missing", r"format", r"type.*error",
        r"cannot read", r"undefined", r"null", r"nan"
    ],
    "auth": [
        r"auth", r"token", r"unauthorized", r"forbidden", r"401", r"403",
        r"permission", r"access denied"
    ],
    "runtime": [
        r"exception", r"error", r"failed", r"crash", r"uncaught",
        r"unhandled", r"reject"
    ],
    "memory": [
        r"memory", r"heap", r"allocation", r"oom", r"out of memory",
        r"leak"
    ],
    "render": [
        r"render", r"component", r"react", r"dom", r"hydration",
        r"layout", r"paint"
    ],
}

SEVERITY_KEYWORDS = {
    "critical": [r"crash", r"fatal", r"oom", r"unhandled.*reject", r"uncaught"],
    "high": [r"error", r"failed", r"exception", r"unauthorized"],
    "medium": [r"warning", r"timeout", r"retry"],
    "low": [r"info", r"deprecated", r"notice"],
}


def normalize_message(message: str) -> str:
    """
    Normalize error message:
    - lowercase
    - replace UUIDs with <uuid>
    - replace numbers with <n>
    - truncate to 500 characters
    """
    if not message:
        return ""

    # Lowercase
    normalized = message.lower()

    # Replace UUIDs
    uuid_pattern = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
    normalized = re.sub(uuid_pattern, '<uuid>', normalized, flags=re.IGNORECASE)

    # Replace numbers (but preserve some context)
    # Replace standalone numbers and numbers in paths/urls
    normalized = re.sub(r'\b\d+\b', '<n>', normalized)
    normalized = re.sub(r':\d+', ':<n>', normalized)  # port numbers
    normalized = re.sub(r'/\d+', '/<n>', normalized)  # path segments

    # Truncate to 500 characters
    if len(normalized) > 500:
        normalized = normalized[:500]

    return normalized


def compute_error_hash(normalized_message: str) -> str:
    """Compute MD5 hash (first 16 hex chars) of normalized message."""
    if not normalized_message:
        return "0" * 16
    md5 = hashlib.md5(normalized_message.encode('utf-8'))
    return md5.hexdigest()[:16]


def categorize_error(message: str) -> str:
    """Categorize error based on patterns."""
    message_lower = message.lower() if message else ""

    for category, patterns in ERROR_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return category

    return "unknown"


def determine_severity(message: str, level: str = None) -> str:
    """Determine error severity based on patterns and log level."""
    message_lower = message.lower() if message else ""

    # Check level first
    if level:
        level_lower = level.lower()
        if level_lower in ["critical", "fatal"]:
            return "critical"
        elif level_lower == "error":
            return "high"
        elif level_lower == "warning" or level_lower == "warn":
            return "medium"
        elif level_lower in ["info", "debug"]:
            return "low"

    # Check message patterns
    for severity, patterns in SEVERITY_KEYWORDS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower):
                return severity

    return "medium"


def get_table_counts(conn: sqlite3.Connection) -> dict:
    """Get row counts for all tables."""
    cursor = conn.cursor()

    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]

    counts = {}
    for table in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            counts[table] = cursor.fetchone()[0]
        except Exception as e:
            counts[table] = f"ERROR: {e}"

    return counts


def get_gui_logs_errors(conn: sqlite3.Connection, limit: int = 5000) -> list:
    """Get GUI logs that are errors."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, ts, level, source, message, stack_trace,
               correlation_id, request_id, profile_id,
               error_category, error_severity, url, component_name
        FROM gui_logs
        WHERE level IN ('error', 'warn', 'warning')
           OR error_category IS NOT NULL
           OR source = 'error'
        ORDER BY ts DESC
        LIMIT ?
    """, (limit,))

    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_all_gui_logs(conn: sqlite3.Connection) -> list:
    """Get all GUI logs."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, ts, level, source, message, stack_trace,
               correlation_id, request_id, profile_id,
               error_category, error_severity, url, component_name
        FROM gui_logs
        ORDER BY ts DESC
    """)

    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_error_summaries(conn: sqlite3.Connection) -> list:
    """Get all error summaries."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM error_summaries ORDER BY occurrence_count DESC
    """)

    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_browser_logs(conn: sqlite3.Connection) -> list:
    """Get browser logs."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM browser_logs ORDER BY ts DESC
    """)

    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_run_instances(conn: sqlite3.Connection) -> list:
    """Get run instances, especially crashed ones."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM run_instances
        ORDER BY start_ts DESC
    """)

    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_audit_events(conn: sqlite3.Connection) -> list:
    """Get audit events."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM audit_events ORDER BY ts DESC
    """)

    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def consolidate_errors(gui_logs: list) -> dict:
    """
    Normalize and deduplicate errors from gui_logs.
    Returns dict keyed by error_hash.
    """
    errors = {}

    for log in gui_logs:
        message = log.get("message") or ""
        if not message:
            continue

        normalized = normalize_message(message)
        error_hash = compute_error_hash(normalized)

        if error_hash not in errors:
            errors[error_hash] = {
                "error_hash": error_hash,
                "normalized_message": normalized,
                "computed_md5_16": error_hash,
                "category_suggested": categorize_error(message),
                "severity_suggested": determine_severity(message, log.get("level")),
                "total_occurrences": 0,
                "first_seen": None,
                "last_seen": None,
                "sample_correlation_ids": [],
                "sample_profiles": [],
                "sample_stack_traces": [],
                "original_messages": [],
            }

        entry = errors[error_hash]
        entry["total_occurrences"] += 1

        ts = log.get("ts")
        if ts:
            if entry["first_seen"] is None or ts < entry["first_seen"]:
                entry["first_seen"] = ts
            if entry["last_seen"] is None or ts > entry["last_seen"]:
                entry["last_seen"] = ts

        # Collect samples (limit to 5 each)
        if log.get("correlation_id") and len(entry["sample_correlation_ids"]) < 5:
            if log["correlation_id"] not in entry["sample_correlation_ids"]:
                entry["sample_correlation_ids"].append(log["correlation_id"])

        if log.get("profile_id") and len(entry["sample_profiles"]) < 5:
            if log["profile_id"] not in entry["sample_profiles"]:
                entry["sample_profiles"].append(log["profile_id"])

        if log.get("stack_trace") and len(entry["sample_stack_traces"]) < 3:
            entry["sample_stack_traces"].append(log["stack_trace"][:1000])

        if len(entry["original_messages"]) < 5:
            entry["original_messages"].append(message[:500])

    return errors


def find_missing_from_summaries(consolidated_errors: dict, error_summaries: list) -> list:
    """Find errors in gui_logs not represented in error_summaries."""
    summary_hashes = set()

    for summary in error_summaries:
        # Get the hash from the summary
        error_hash = summary.get("error_hash")
        if error_hash:
            summary_hashes.add(error_hash)

    missing = []
    for error_hash, error_data in consolidated_errors.items():
        if error_hash not in summary_hashes:
            missing.append({
                "error_hash": error_hash,
                "normalized_message": error_data["normalized_message"],
                "occurrences": error_data["total_occurrences"],
                "category": error_data["category_suggested"],
                "severity": error_data["severity_suggested"],
                "first_seen": error_data["first_seen"],
                "last_seen": error_data["last_seen"],
            })

    # Sort by occurrences descending
    missing.sort(key=lambda x: x["occurrences"], reverse=True)
    return missing


def find_summary_inconsistencies(consolidated_errors: dict, error_summaries: list) -> list:
    """Find inconsistencies between error_summaries and gui_logs."""
    inconsistencies = []

    for summary in error_summaries:
        error_hash = summary.get("error_hash")
        if not error_hash:
            continue

        if error_hash in consolidated_errors:
            computed = consolidated_errors[error_hash]

            # Check occurrence count
            if summary.get("occurrence_count") != computed["total_occurrences"]:
                inconsistencies.append({
                    "error_hash": error_hash,
                    "issue": "occurrence_count_mismatch",
                    "summary_value": summary.get("occurrence_count"),
                    "computed_value": computed["total_occurrences"],
                })

            # Check first_seen
            if summary.get("first_seen") and computed["first_seen"]:
                if abs(summary["first_seen"] - computed["first_seen"]) > 1000:  # 1 second tolerance
                    inconsistencies.append({
                        "error_hash": error_hash,
                        "issue": "first_seen_mismatch",
                        "summary_value": summary.get("first_seen"),
                        "computed_value": computed["first_seen"],
                    })

            # Check last_seen
            if summary.get("last_seen") and computed["last_seen"]:
                if abs(summary["last_seen"] - computed["last_seen"]) > 1000:
                    inconsistencies.append({
                        "error_hash": error_hash,
                        "issue": "last_seen_mismatch",
                        "summary_value": summary.get("last_seen"),
                        "computed_value": computed["last_seen"],
                    })
        else:
            # Summary exists but no matching gui_logs
            inconsistencies.append({
                "error_hash": error_hash,
                "issue": "orphaned_summary",
                "summary_value": summary.get("occurrence_count"),
                "computed_value": 0,
            })

    return inconsistencies


def build_incident_timelines(
    consolidated_errors: dict,
    gui_logs: list,
    browser_logs: list,
    run_instances: list,
    audit_events: list,
    top_n: int = 50
) -> list:
    """Build incident timelines for top N error hashes."""

    # Get top N errors by occurrence
    sorted_errors = sorted(
        consolidated_errors.values(),
        key=lambda x: x["total_occurrences"],
        reverse=True
    )[:top_n]

    # Index logs by various keys
    browser_by_profile = defaultdict(list)
    browser_by_run = defaultdict(list)
    for log in browser_logs:
        if log.get("profile_id"):
            browser_by_profile[log["profile_id"]].append(log)
        if log.get("run_id"):
            browser_by_run[log["run_id"]].append(log)

    runs_by_profile = defaultdict(list)
    for run in run_instances:
        if run.get("profile_id"):
            runs_by_profile[run["profile_id"]].append(run)

    audit_by_profile = defaultdict(list)
    audit_by_correlation = defaultdict(list)
    for event in audit_events:
        if event.get("profile_id"):
            audit_by_profile[event["profile_id"]].append(event)
        if event.get("correlation_id"):
            audit_by_correlation[event["correlation_id"]].append(event)

    timelines = []

    for error in sorted_errors:
        error_hash = error["error_hash"]

        # Find all gui_logs for this error
        matching_logs = []
        for log in gui_logs:
            msg = log.get("message") or ""
            normalized = normalize_message(msg)
            if compute_error_hash(normalized) == error_hash:
                matching_logs.append(log)

        # Collect related events
        timeline_events = []
        seen_profiles = set()
        seen_correlations = set()
        seen_runs = set()

        for log in matching_logs[:20]:  # Limit to 20 instances per error
            # Add the gui log event
            timeline_events.append({
                "type": "gui_log",
                "ts": log.get("ts"),
                "level": log.get("level"),
                "source": log.get("source"),
                "message": (log.get("message") or "")[:200],
                "correlation_id": log.get("correlation_id"),
                "profile_id": log.get("profile_id"),
            })

            profile_id = log.get("profile_id")
            correlation_id = log.get("correlation_id")

            # Add related browser logs
            if profile_id and profile_id not in seen_profiles:
                seen_profiles.add(profile_id)
                for blog in browser_by_profile.get(profile_id, [])[:5]:
                    timeline_events.append({
                        "type": "browser_log",
                        "ts": blog.get("ts"),
                        "level": blog.get("level"),
                        "message": (blog.get("message") or "")[:200],
                        "profile_id": profile_id,
                    })

                # Add related run instances
                for run in runs_by_profile.get(profile_id, [])[:3]:
                    if run.get("id") not in seen_runs:
                        seen_runs.add(run.get("id"))
                        timeline_events.append({
                            "type": "run_instance",
                            "ts": run.get("start_ts"),
                            "status": run.get("status"),
                            "profile_id": profile_id,
                            "run_id": run.get("id"),
                            "error_message": run.get("error_message"),
                        })

                # Add related audit events
                for event in audit_by_profile.get(profile_id, [])[:5]:
                    timeline_events.append({
                        "type": "audit_event",
                        "ts": event.get("ts"),
                        "event_type": event.get("event_type"),
                        "profile_id": profile_id,
                    })

            # Add audit events by correlation
            if correlation_id and correlation_id not in seen_correlations:
                seen_correlations.add(correlation_id)
                for event in audit_by_correlation.get(correlation_id, [])[:3]:
                    timeline_events.append({
                        "type": "audit_event",
                        "ts": event.get("ts"),
                        "event_type": event.get("event_type"),
                        "correlation_id": correlation_id,
                    })

        # Sort timeline by timestamp
        timeline_events.sort(key=lambda x: x.get("ts") or 0)

        timelines.append({
            "error_hash": error_hash,
            "normalized_message": error["normalized_message"][:200],
            "total_occurrences": error["total_occurrences"],
            "category": error["category_suggested"],
            "severity": error["severity_suggested"],
            "first_seen": error["first_seen"],
            "last_seen": error["last_seen"],
            "timeline": timeline_events[:100],  # Limit timeline entries
        })

    return timelines


def main():
    """Main analysis function."""
    print("=" * 60)
    print("OBSERVABILITY SYSTEM ANALYSIS")
    print("=" * 60)

    # Connect to database
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Ensure output directory exists
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Get table counts
    print("\n[1] Getting table counts...")
    table_counts = get_table_counts(conn)

    # Write table_counts.tsv
    with open(OUT_DIR / "table_counts.tsv", "w") as f:
        f.write("table\tcount\n")
        for table, count in sorted(table_counts.items()):
            f.write(f"{table}\t{count}\n")
    print(f"    Written: {OUT_DIR / 'table_counts.tsv'}")

    # Print summary
    print("\n    Table Row Counts:")
    for table, count in sorted(table_counts.items()):
        print(f"      {table}: {count}")

    # 2. Get all data
    print("\n[2] Extracting data from database...")
    all_gui_logs = get_all_gui_logs(conn)
    print(f"    GUI logs: {len(all_gui_logs)}")

    gui_errors = get_gui_logs_errors(conn)
    print(f"    GUI errors: {len(gui_errors)}")

    error_summaries = get_error_summaries(conn)
    print(f"    Error summaries: {len(error_summaries)}")

    browser_logs = get_browser_logs(conn)
    print(f"    Browser logs: {len(browser_logs)}")

    run_instances = get_run_instances(conn)
    print(f"    Run instances: {len(run_instances)}")

    audit_events = get_audit_events(conn)
    print(f"    Audit events: {len(audit_events)}")

    # 3. Consolidate errors
    print("\n[3] Normalizing and deduplicating errors...")
    consolidated_errors = consolidate_errors(all_gui_logs)
    print(f"    Unique error hashes: {len(consolidated_errors)}")

    # Write errors_consolidated.json
    errors_list = sorted(
        consolidated_errors.values(),
        key=lambda x: x["total_occurrences"],
        reverse=True
    )

    # Remove internal fields for output
    for error in errors_list:
        error.pop("original_messages", None)

    with open(OUT_DIR / "errors_consolidated.json", "w", encoding="utf-8") as f:
        json.dump(errors_list, f, indent=2, ensure_ascii=False)
    print(f"    Written: {OUT_DIR / 'errors_consolidated.json'}")

    # 4. Find missing from error_summaries
    print("\n[4] Finding errors not in error_summaries...")
    missing = find_missing_from_summaries(consolidated_errors, error_summaries)
    print(f"    Missing from error_summaries: {len(missing)}")

    with open(OUT_DIR / "missing_from_error_summaries.json", "w", encoding="utf-8") as f:
        json.dump(missing, f, indent=2, ensure_ascii=False)
    print(f"    Written: {OUT_DIR / 'missing_from_error_summaries.json'}")

    # 5. Find inconsistencies
    print("\n[5] Checking for inconsistencies...")
    inconsistencies = find_summary_inconsistencies(consolidated_errors, error_summaries)
    print(f"    Inconsistencies found: {len(inconsistencies)}")

    with open(OUT_DIR / "summary_inconsistencies.json", "w", encoding="utf-8") as f:
        json.dump(inconsistencies, f, indent=2, ensure_ascii=False)
    print(f"    Written: {OUT_DIR / 'summary_inconsistencies.json'}")

    # 6. Build incident timelines
    print("\n[6] Building incident timelines (top 50)...")
    timelines = build_incident_timelines(
        consolidated_errors,
        all_gui_logs,
        browser_logs,
        run_instances,
        audit_events,
        top_n=50
    )

    with open(OUT_DIR / "incidents_timelines.json", "w", encoding="utf-8") as f:
        json.dump(timelines, f, indent=2, ensure_ascii=False)
    print(f"    Written: {OUT_DIR / 'incidents_timelines.json'}")

    # 7. Generate audit report data
    print("\n[7] Generating audit report data...")

    # Calculate statistics
    empty_tables = [t for t, c in table_counts.items() if c == 0]
    populated_tables = [(t, c) for t, c in table_counts.items() if c > 0]

    # Top 10 error clusters
    top_10_errors = errors_list[:10]

    # Crashed runs
    crashed_runs = [r for r in run_instances if r.get("status") == "crashed" or r.get("error_message")]

    audit_report = {
        "analysis_timestamp": datetime.now().isoformat(),
        "database_path": DB_PATH,
        "table_statistics": {
            "total_tables": len(table_counts),
            "empty_tables": empty_tables,
            "populated_tables": dict(populated_tables),
        },
        "error_analysis": {
            "total_gui_logs": len(all_gui_logs),
            "total_errors": len(gui_errors),
            "unique_error_hashes": len(consolidated_errors),
            "errors_in_summaries": len(error_summaries),
            "missing_from_summaries": len(missing),
            "inconsistencies": len(inconsistencies),
        },
        "top_10_errors": top_10_errors,
        "crashed_runs": len(crashed_runs),
        "missing_correlation_ids": sum(1 for log in all_gui_logs if not log.get("correlation_id")),
    }

    with open(OUT_DIR / "audit_report_data.json", "w", encoding="utf-8") as f:
        json.dump(audit_report, f, indent=2, ensure_ascii=False)
    print(f"    Written: {OUT_DIR / 'audit_report_data.json'}")

    conn.close()

    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)
    print(f"\nOutput files in: {OUT_DIR}")

    return audit_report, top_10_errors, missing, inconsistencies, table_counts


if __name__ == "__main__":
    main()
