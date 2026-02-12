"""
Error Summaries Reconciliation Script

Recomputes error_hash for all gui_logs, reconciles with error_summaries,
and produces a reconciliation report.

Usage:
    python tools/reconcile_error_summaries.py --db DB_PATH --out OUT_DIR [--fix]
"""

import argparse
import hashlib
import json
import re
import sqlite3
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

# Normalization patterns (same as aggregate_errors.py)
UUID_PATTERN = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
    re.IGNORECASE
)
NUMBER_PATTERN = re.compile(r'\b\d+\b')
PORT_PATTERN = re.compile(r':\d+')
PATH_NUMBER_PATTERN = re.compile(r'/\d+')


def normalize_message(message: str, max_length: int = 500) -> str:
    """Normalize error message for deduplication."""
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


def reconcile(db_path: str, out_dir: str, fix: bool = False) -> dict[str, Any]:
    """
    Reconcile error_summaries with gui_logs.

    Args:
        db_path: Path to SQLite database
        out_dir: Output directory for reports
        fix: If True, update database to fix issues

    Returns:
        Reconciliation report
    """
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    print(f"Reconciling {db_path}...")
    print(f"Output: {out_dir}")
    print(f"Fix mode: {fix}")

    # Step 1: Recompute hashes for all error gui_logs
    print("\n[1] Recomputing error hashes from gui_logs...")
    cursor = conn.execute("""
        SELECT id, ts, level, source, message, correlation_id, profile_id, url, component_name
        FROM gui_logs
        WHERE level IN ('error', 'warn', 'warning')
        ORDER BY ts ASC
    """)
    rows = cursor.fetchall()
    print(f"    Found {len(rows)} error logs")

    # Aggregate by computed hash
    computed = defaultdict(lambda: {
        "count": 0,
        "first_seen": None,
        "last_seen": None,
        "first_message": None,
        "last_correlation_id": None,
        "last_profile_id": None,
        "sample_ids": [],
    })

    for row in rows:
        message = row["message"] or ""
        normalized = normalize_message(message)
        error_hash = compute_error_hash(normalized)

        entry = computed[error_hash]
        entry["count"] += 1

        ts = row["ts"]
        if entry["first_seen"] is None or ts < entry["first_seen"]:
            entry["first_seen"] = ts
            entry["first_message"] = message[:500]

        if entry["last_seen"] is None or ts > entry["last_seen"]:
            entry["last_seen"] = ts
            entry["last_correlation_id"] = row["correlation_id"]
            entry["last_profile_id"] = row["profile_id"]

        if len(entry["sample_ids"]) < 5:
            entry["sample_ids"].append(row["id"])

    print(f"    Computed {len(computed)} unique error hashes")

    # Step 2: Load current error_summaries
    print("\n[2] Loading current error_summaries...")
    cursor = conn.execute("SELECT * FROM error_summaries ORDER BY occurrence_count DESC")
    summary_rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    summaries = {row["error_hash"]: dict(zip(columns, row)) for row in summary_rows}
    print(f"    Found {len(summaries)} existing summaries")

    # Step 3: Compare and find discrepancies
    print("\n[3] Comparing computed vs existing summaries...")

    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "db_path": db_path,
        "total_error_logs": len(rows),
        "computed_unique_hashes": len(computed),
        "existing_summaries": len(summaries),
        "orphaned_summaries": [],
        "missing_from_summaries": [],
        "count_mismatches": [],
        "timestamp_mismatches": [],
        "rows_fixed": 0,
    }

    # Find orphaned summaries (in summaries but not in computed)
    for error_hash, summary in summaries.items():
        if error_hash not in computed:
            report["orphaned_summaries"].append({
                "error_hash": error_hash,
                "occurrence_count": summary["occurrence_count"],
                "first_message": (summary.get("first_message") or "")[:200],
                "reason": "No matching gui_logs found with this hash",
            })

    # Find missing from summaries and mismatches
    for error_hash, comp_data in computed.items():
        if error_hash not in summaries:
            report["missing_from_summaries"].append({
                "error_hash": error_hash,
                "computed_count": comp_data["count"],
                "first_message": comp_data["first_message"][:200] if comp_data["first_message"] else "",
                "sample_ids": comp_data["sample_ids"],
            })
        else:
            summary = summaries[error_hash]
            # Check count
            if summary["occurrence_count"] != comp_data["count"]:
                report["count_mismatches"].append({
                    "error_hash": error_hash,
                    "summary_count": summary["occurrence_count"],
                    "computed_count": comp_data["count"],
                    "difference": comp_data["count"] - summary["occurrence_count"],
                })

            # Check timestamps (allow 1 second tolerance)
            if summary["first_seen"] and comp_data["first_seen"]:
                if abs(summary["first_seen"] - comp_data["first_seen"]) > 1000:
                    report["timestamp_mismatches"].append({
                        "error_hash": error_hash,
                        "field": "first_seen",
                        "summary_value": summary["first_seen"],
                        "computed_value": comp_data["first_seen"],
                    })
            if summary["last_seen"] and comp_data["last_seen"]:
                if abs(summary["last_seen"] - comp_data["last_seen"]) > 1000:
                    report["timestamp_mismatches"].append({
                        "error_hash": error_hash,
                        "field": "last_seen",
                        "summary_value": summary["last_seen"],
                        "computed_value": comp_data["last_seen"],
                    })

    print(f"    Orphaned summaries: {len(report['orphaned_summaries'])}")
    print(f"    Missing from summaries: {len(report['missing_from_summaries'])}")
    print(f"    Count mismatches: {len(report['count_mismatches'])}")
    print(f"    Timestamp mismatches: {len(report['timestamp_mismatches'])}")

    # Step 4: Fix issues if requested
    if fix:
        print("\n[4] Fixing issues...")

        # Delete orphaned summaries
        for orphan in report["orphaned_summaries"]:
            conn.execute("DELETE FROM error_summaries WHERE error_hash = ?", (orphan["error_hash"],))
            report["rows_fixed"] += 1
            print(f"    Deleted orphan: {orphan['error_hash']}")

        # Update mismatched counts
        for mismatch in report["count_mismatches"]:
            comp = computed[mismatch["error_hash"]]
            conn.execute(
                """UPDATE error_summaries SET
                   occurrence_count = ?, first_seen = ?, last_seen = ?,
                   last_correlation_id = ?, last_profile_id = ?
                   WHERE error_hash = ?""",
                (
                    comp["count"],
                    comp["first_seen"],
                    comp["last_seen"],
                    comp["last_correlation_id"],
                    comp["last_profile_id"],
                    mismatch["error_hash"],
                )
            )
            report["rows_fixed"] += 1
            print(f"    Fixed count: {mismatch['error_hash']} ({mismatch['summary_count']} -> {mismatch['computed_count']})")

        # Insert missing summaries (top 100 by count)
        missing_sorted = sorted(report["missing_from_summaries"], key=lambda x: x["computed_count"], reverse=True)
        for missing in missing_sorted[:100]:
            comp = computed[missing["error_hash"]]
            message = comp["first_message"] or ""

            # Categorize (order matters - more specific patterns first)
            category = "unknown"
            severity = "medium"
            msg_lower = message.lower()

            # Check validation patterns first (profile-related errors and API 400s)
            validation_patterns = [
                r"profile.*not.*running", r"profile_not_running",
                r"profile.*locked", r"profile_locked",
                r"failed.*to.*stop", r"failed.*to.*export",
                r"api\s*error:.*\/stop.*-?\s*400", r"api\s*error:.*\/cookie.*-?\s*400",
                r"api\s*error:.*\/session.*-?\s*400", r"api\s*error:.*\/export.*-?\s*400",
                r"api\s*error:.*-?\s*400", r"status.*code.*400",
                r"invalid", r"required", r"409", r"conflict",
            ]
            if any(re.search(p, msg_lower) for p in validation_patterns):
                category = "validation"
                severity = "low"
            elif any(re.search(p, msg_lower) for p in [r"crash", r"abnormal.*termination", r"uncaught", r"unhandled"]):
                category = "runtime"
                severity = "high"
            elif any(re.search(p, msg_lower) for p in [r"slow\s*api", r"csp.*violation"]):
                category = "network"
                severity = "low"
            elif any(re.search(p, msg_lower) for p in [r"xmlhttprequest", r"network", r"xhr", r"http", r"timeout"]):
                category = "network"
                severity = "medium"
            elif any(re.search(p, msg_lower) for p in [r"auth", r"401", r"403", r"unauthorized"]):
                category = "auth"
                severity = "high"
            elif any(re.search(p, msg_lower) for p in [r"memory", r"heap", r"oom"]):
                category = "memory"
                severity = "critical"

            conn.execute(
                """INSERT INTO error_summaries (
                    error_hash, error_category, error_severity, first_message,
                    resolution_hint, occurrence_count, first_seen, last_seen,
                    last_correlation_id, last_profile_id, is_resolved,
                    affected_urls, affected_components
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '[]', '[]')""",
                (
                    missing["error_hash"],
                    category,
                    severity,
                    message[:2000],
                    f"Check {category} errors",
                    comp["count"],
                    comp["first_seen"],
                    comp["last_seen"],
                    comp["last_correlation_id"],
                    comp["last_profile_id"],
                )
            )
            report["rows_fixed"] += 1

        conn.commit()
        print(f"    Total rows fixed: {report['rows_fixed']}")

    # Step 5: Write report
    print("\n[5] Writing reconciliation report...")
    report_path = out_path / "reconciliation_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"    Written: {report_path}")

    # Export updated error_summaries
    if fix:
        cursor = conn.execute("SELECT * FROM error_summaries ORDER BY occurrence_count DESC")
        summary_rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        after_path = out_path / "error_summaries_after.tsv"
        with open(after_path, "w", encoding="utf-8") as f:
            f.write("\t".join(columns) + "\n")
            for row in summary_rows:
                f.write("\t".join(str(v) if v is not None else "" for v in row) + "\n")
        print(f"    Written: {after_path}")

    conn.close()

    print("\n=== RECONCILIATION SUMMARY ===")
    print(f"Total error logs: {report['total_error_logs']}")
    print(f"Unique hashes computed: {report['computed_unique_hashes']}")
    print(f"Existing summaries: {report['existing_summaries']}")
    print(f"Orphaned (removed): {len(report['orphaned_summaries'])}")
    print(f"Missing (added): {min(len(report['missing_from_summaries']), 100)}")
    print(f"Count mismatches (fixed): {len(report['count_mismatches'])}")
    print(f"Total rows fixed: {report['rows_fixed']}")

    return report


def main():
    parser = argparse.ArgumentParser(description="Reconcile error_summaries with gui_logs")
    parser.add_argument("--db", required=True, help="Path to SQLite database")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--fix", action="store_true", help="Apply fixes to database")
    args = parser.parse_args()

    reconcile(args.db, args.out, args.fix)


if __name__ == "__main__":
    main()
