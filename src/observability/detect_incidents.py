"""
Incident Detection Algorithm

Implements a sliding-window spike detection algorithm that analyzes
error patterns in gui_logs and alerts on anomalies.

Features:
- Sliding window analysis (configurable time range)
- Error category aggregation
- Severity scoring based on count and session spread
- Threshold-based alerting (CRITICAL/WARNING/INFO)

Usage:
    python -m src.observability.detect_incidents [--window MINUTES] [--threshold SCORE]
"""

import argparse
import sqlite3
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = r"C:\ProgramData\SuperBrowser\data\superbrowser.sqlite"


@dataclass
class Anomaly:
    """Represents a detected anomaly."""
    error_hash: str
    error_category: str
    error_stub: str
    count: int
    distinct_sessions: int
    score: float
    severity: str  # CRITICAL, WARNING, INFO
    first_seen_ms: int
    last_seen_ms: int
    sample_message: str


@dataclass
class DetectionReport:
    """Summary of detection run."""
    window_start_ms: int
    window_end_ms: int
    window_minutes: int
    total_errors: int
    unique_patterns: int
    anomalies: list[Anomaly]
    health_status: str  # HEALTHY, DEGRADED, CRITICAL
    timestamp: str


def compute_severity_score(count: int, distinct_sessions: int, error_category: str) -> tuple[float, str]:
    """
    Compute anomaly score and severity level.

    Scoring formula:
    - Base: error count
    - Multiplier: session spread (errors across many sessions = worse)
    - Category weight: some categories are inherently more severe

    Returns:
        (score, severity_level)
    """
    # Category severity weights
    category_weights = {
        "memory": 2.0,      # Memory issues are critical
        "auth": 1.5,        # Auth failures are important
        "runtime": 1.3,     # Runtime errors affect functionality
        "network": 1.0,     # Network errors are common
        "validation": 0.8,  # Validation errors are often user mistakes
        "render": 1.1,      # Render errors affect UX
        "unknown": 1.0,
    }

    weight = category_weights.get(error_category, 1.0)

    # Session spread factor (errors across many sessions = worse)
    session_factor = 1 + (distinct_sessions * 0.5)

    # Base score
    score = count * weight * session_factor

    # Determine severity
    if score > 100 or (error_category == "memory" and count > 5):
        severity = "CRITICAL"
    elif score > 30 or (error_category in ("auth", "runtime") and count > 10):
        severity = "WARNING"
    else:
        severity = "INFO"

    return round(score, 2), severity


def detect_spikes(
    db_path: str = DB_PATH,
    window_minutes: int = 60,
    threshold_score: float = 10.0,
    verbose: bool = True
) -> DetectionReport:
    """
    Detect error spikes in the given time window.

    Args:
        db_path: Path to SQLite database
        window_minutes: Time window to analyze (in minutes)
        threshold_score: Minimum score to report as anomaly
        verbose: Print results to stdout

    Returns:
        DetectionReport with findings
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Time window in milliseconds (gui_logs uses ms)
    now_ms = int(time.time() * 1000)
    start_ms = now_ms - (window_minutes * 60 * 1000)

    if verbose:
        print("=" * 70)
        print("INCIDENT DETECTION REPORT")
        print("=" * 70)
        print(f"\nAnalysis window: {window_minutes} minutes")
        print(f"Start: {datetime.fromtimestamp(start_ms/1000).isoformat()}")
        print(f"End:   {datetime.fromtimestamp(now_ms/1000).isoformat()}")
        print(f"Threshold score: {threshold_score}")
        print()

    # Query error patterns in window
    query = """
    SELECT
        COALESCE(
            (SELECT error_hash FROM error_summaries es
             WHERE es.first_message LIKE '%' || substr(g.message, 1, 50) || '%'
             LIMIT 1),
            substr(g.message, 1, 16)
        ) as error_pattern,
        g.error_category,
        substr(g.message, 1, 80) as error_stub,
        g.message as full_message,
        COUNT(*) as count,
        COUNT(DISTINCT g.correlation_id) as distinct_sessions,
        MIN(g.ts) as first_seen,
        MAX(g.ts) as last_seen
    FROM gui_logs g
    WHERE g.ts > ?
      AND g.level IN ('error', 'warn', 'warning')
    GROUP BY error_pattern, g.error_category
    ORDER BY count DESC
    LIMIT 50
    """

    rows = cursor.execute(query, (start_ms,)).fetchall()

    # Get total error count in window
    total_errors = cursor.execute(
        "SELECT COUNT(*) FROM gui_logs WHERE ts > ? AND level IN ('error', 'warn', 'warning')",
        (start_ms,)
    ).fetchone()[0]

    anomalies = []

    if verbose:
        print("-" * 70)
        print(f"{'STATUS':<10} {'SCORE':>7} {'COUNT':>6} {'SESS':>5}  CATEGORY / ERROR")
        print("-" * 70)

    for row in rows:
        error_pattern = row["error_pattern"] or "unknown"
        error_category = row["error_category"] or "unknown"
        error_stub = row["error_stub"] or ""
        count = row["count"]
        sessions = row["distinct_sessions"] or 1

        score, severity = compute_severity_score(count, sessions, error_category)

        if score >= threshold_score or severity in ("CRITICAL", "WARNING"):
            anomaly = Anomaly(
                error_hash=error_pattern,
                error_category=error_category,
                error_stub=error_stub[:80],
                count=count,
                distinct_sessions=sessions,
                score=score,
                severity=severity,
                first_seen_ms=row["first_seen"],
                last_seen_ms=row["last_seen"],
                sample_message=row["full_message"][:200] if row["full_message"] else ""
            )
            anomalies.append(anomaly)

            if verbose:
                status_color = {
                    "CRITICAL": "CRITICAL",
                    "WARNING": "WARNING ",
                    "INFO": "INFO    "
                }.get(severity, "INFO    ")

                # Use safe_print to handle encoding issues on Windows
                safe_print(f"[{status_color}] {score:>6.1f} {count:>6} {sessions:>5}  {error_category}: {error_stub[:50]}...")

    # Determine overall health status
    critical_count = sum(1 for a in anomalies if a.severity == "CRITICAL")
    warning_count = sum(1 for a in anomalies if a.severity == "WARNING")

    if critical_count > 0:
        health_status = "CRITICAL"
    elif warning_count > 3:
        health_status = "DEGRADED"
    elif total_errors > 100:
        health_status = "DEGRADED"
    else:
        health_status = "HEALTHY"

    report = DetectionReport(
        window_start_ms=start_ms,
        window_end_ms=now_ms,
        window_minutes=window_minutes,
        total_errors=total_errors,
        unique_patterns=len(rows),
        anomalies=anomalies,
        health_status=health_status,
        timestamp=datetime.utcnow().isoformat() + "Z"
    )

    if verbose:
        print("-" * 70)
        print(f"\nSUMMARY:")
        print(f"  Total errors in window: {total_errors}")
        print(f"  Unique error patterns: {len(rows)}")
        print(f"  Anomalies detected: {len(anomalies)}")
        print(f"    - CRITICAL: {critical_count}")
        print(f"    - WARNING:  {warning_count}")
        print(f"    - INFO:     {len(anomalies) - critical_count - warning_count}")
        print(f"\n  SYSTEM HEALTH: {health_status}")

        if health_status == "CRITICAL":
            print("\n  ACTION REQUIRED: Investigate critical errors immediately!")
        elif health_status == "DEGRADED":
            print("\n  ATTENTION: System experiencing elevated error rates.")
        else:
            print("\n  All systems nominal.")

    conn.close()
    return report


def run_continuous_detection(
    db_path: str = DB_PATH,
    window_minutes: int = 15,
    threshold_score: float = 10.0,
    interval_seconds: int = 60
):
    """
    Run detection continuously at specified intervals.

    Args:
        db_path: Path to SQLite database
        window_minutes: Time window for each check
        threshold_score: Minimum score to alert
        interval_seconds: Time between checks
    """
    print(f"Starting continuous detection (Ctrl+C to stop)")
    print(f"  Window: {window_minutes} min, Interval: {interval_seconds}s, Threshold: {threshold_score}")
    print()

    try:
        while True:
            report = detect_spikes(
                db_path=db_path,
                window_minutes=window_minutes,
                threshold_score=threshold_score,
                verbose=True
            )

            # Simple alerting - in production, send to webhook/Slack/etc
            if report.health_status == "CRITICAL":
                print("\n" + "!" * 70)
                print("! ALERT: CRITICAL HEALTH STATUS DETECTED")
                print("!" * 70 + "\n")

            print(f"\nNext check in {interval_seconds} seconds...\n")
            time.sleep(interval_seconds)

    except KeyboardInterrupt:
        print("\nDetection stopped.")


def export_report_json(report: DetectionReport, output_path: Path) -> None:
    """Export detection report to JSON."""
    import json

    data = {
        "timestamp": report.timestamp,
        "window": {
            "start_ms": report.window_start_ms,
            "end_ms": report.window_end_ms,
            "minutes": report.window_minutes,
        },
        "summary": {
            "total_errors": report.total_errors,
            "unique_patterns": report.unique_patterns,
            "anomaly_count": len(report.anomalies),
            "health_status": report.health_status,
        },
        "anomalies": [
            {
                "error_hash": a.error_hash,
                "category": a.error_category,
                "error_stub": a.error_stub,
                "count": a.count,
                "sessions": a.distinct_sessions,
                "score": a.score,
                "severity": a.severity,
                "sample": a.sample_message,
            }
            for a in report.anomalies
        ]
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"\nReport exported to: {output_path}")


def safe_print(text: str) -> None:
    """Print text, replacing non-ASCII characters to avoid encoding errors."""
    try:
        print(text)
    except UnicodeEncodeError:
        # Replace non-ASCII characters with ?
        print(text.encode('ascii', 'replace').decode('ascii'))


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Detect error spikes and anomalies in GUI logs"
    )
    parser.add_argument(
        "--window", type=int, default=60,
        help="Time window in minutes (default: 60)"
    )
    parser.add_argument(
        "--threshold", type=float, default=10.0,
        help="Minimum anomaly score to report (default: 10.0)"
    )
    parser.add_argument(
        "--db", type=str, default=DB_PATH,
        help="Path to SQLite database"
    )
    parser.add_argument(
        "--continuous", action="store_true",
        help="Run continuous detection"
    )
    parser.add_argument(
        "--interval", type=int, default=60,
        help="Interval between checks in continuous mode (default: 60s)"
    )
    parser.add_argument(
        "--output", type=str,
        help="Export report to JSON file"
    )

    args = parser.parse_args()

    if not Path(args.db).exists():
        print(f"ERROR: Database not found at {args.db}")
        return 1

    if args.continuous:
        run_continuous_detection(
            db_path=args.db,
            window_minutes=args.window,
            threshold_score=args.threshold,
            interval_seconds=args.interval
        )
    else:
        report = detect_spikes(
            db_path=args.db,
            window_minutes=args.window,
            threshold_score=args.threshold,
            verbose=True
        )

        if args.output:
            export_report_json(report, Path(args.output))

        # Return non-zero if critical
        return 1 if report.health_status == "CRITICAL" else 0


if __name__ == "__main__":
    sys.exit(main())
