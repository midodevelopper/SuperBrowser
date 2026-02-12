"""
Observability Pipeline Verification Script

Generates synthetic API traffic to verify that the logging middleware
correctly populates api_request_logs and performance_metrics tables.

Usage:
    python tools/verify_observability.py
"""

import sqlite3
import sys
import time
from pathlib import Path

# Try to import requests, fall back to urllib if not available
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    import urllib.error
    import json as json_module
    HAS_REQUESTS = False

DB_PATH = r"C:\ProgramData\SuperBrowser\data\superbrowser.sqlite"
BASE_URL = "http://localhost:8765/api/v1"


def make_request(method: str, endpoint: str, headers: dict = None, json_data: dict = None) -> tuple[int, str]:
    """Make HTTP request using requests or urllib."""
    url = f"{BASE_URL}{endpoint}"
    headers = headers or {}

    if HAS_REQUESTS:
        try:
            if method == "GET":
                resp = requests.get(url, headers=headers, timeout=5)
            else:
                resp = requests.post(url, json=json_data, headers=headers, timeout=5)
            return resp.status_code, resp.text
        except requests.RequestException as e:
            return 0, str(e)
    else:
        # Fallback to urllib
        try:
            req = urllib.request.Request(url, headers=headers)
            if method == "POST" and json_data:
                req.data = json_module.dumps(json_data).encode('utf-8')
                req.add_header('Content-Type', 'application/json')
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            return e.code, str(e)
        except urllib.error.URLError as e:
            return 0, str(e)


def generate_traffic():
    """Generate synthetic API traffic to test logging middleware."""
    print("=" * 60)
    print("OBSERVABILITY PIPELINE VERIFICATION")
    print("=" * 60)
    print(f"\nTarget: {BASE_URL}")
    print(f"Database: {DB_PATH}\n")

    results = []

    # Test 1: Health check (should be logged to api_request_logs)
    print("[1] Testing health endpoint...")
    status, body = make_request(
        "GET", "/health",
        headers={
            "X-Correlation-ID": "verify-corr-001",
            "X-Request-ID": "verify-req-001"
        }
    )
    results.append(("GET /health", status, "OK" if status == 200 else "FAIL"))
    print(f"    Status: {status} - {'OK' if status == 200 else 'FAIL (backend may not be running)'}")

    # Test 2: Profiles list (should be logged)
    print("[2] Testing profiles endpoint...")
    status, body = make_request(
        "GET", "/profiles?limit=5",
        headers={
            "X-Correlation-ID": "verify-corr-002",
            "X-Request-ID": "verify-req-002"
        }
    )
    results.append(("GET /profiles", status, "OK" if status in (200, 401, 403) else "FAIL"))
    print(f"    Status: {status}")

    # Test 3: Post a performance metric
    print("[3] Testing observability/metrics endpoint...")
    status, body = make_request(
        "POST", "/observability/metrics",
        headers={
            "X-Correlation-ID": "verify-corr-003",
            "X-Request-ID": "verify-req-003"
        },
        json_data={
            "metric_type": "page_load",
            "metric_name": "verification_test",
            "value": 1250.5,
            "unit": "ms",
            "source": "verification_script",
            "page_url": "/verification",
            "profile_id": "00000000-0000-0000-0000-000000000000"
        }
    )
    results.append(("POST /observability/metrics", status, "OK" if status in (200, 201, 422) else "FAIL"))
    print(f"    Status: {status}")

    # Test 4: Post a session event
    print("[4] Testing observability/sessions endpoint...")
    status, body = make_request(
        "POST", "/observability/sessions",
        headers={
            "X-Correlation-ID": "verify-corr-004",
            "X-Request-ID": "verify-req-004"
        },
        json_data={
            "session_id": "verify-session-001",
            "event_type": "start",
            "page_url": "/verification",
            "user_agent": "VerificationScript/1.0"
        }
    )
    results.append(("POST /observability/sessions", status, "OK" if status in (200, 201, 422) else "FAIL"))
    print(f"    Status: {status}")

    # Wait for async writes
    print("\n[5] Waiting 2 seconds for database writes...")
    time.sleep(2)

    return results


def check_database():
    """Check database tables for logged data."""
    print("\n" + "=" * 60)
    print("DATABASE VERIFICATION")
    print("=" * 60 + "\n")

    if not Path(DB_PATH).exists():
        print(f"ERROR: Database not found at {DB_PATH}")
        return False

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    all_pass = True

    # Check 1: api_request_logs count
    try:
        count = cursor.execute("SELECT COUNT(*) FROM api_request_logs").fetchone()[0]
        status = "PASS" if count > 0 else "FAIL"
        if count == 0:
            all_pass = False
        print(f"[CHECK 1] api_request_logs count: {count} - {status}")

        if count > 0:
            # Show recent entries
            rows = cursor.execute("""
                SELECT id, method, path, status_code, duration_ms, correlation_id
                FROM api_request_logs
                ORDER BY ts DESC
                LIMIT 5
            """).fetchall()
            print("    Recent entries:")
            for row in rows:
                print(f"      {row[1]} {row[2]} -> {row[3]} ({row[4]}ms) corr={row[5]}")
    except sqlite3.OperationalError as e:
        print(f"[CHECK 1] api_request_logs: ERROR - {e}")
        all_pass = False

    # Check 2: performance_metrics count
    try:
        count = cursor.execute("SELECT COUNT(*) FROM performance_metrics").fetchone()[0]
        status = "PASS" if count > 0 else "PENDING"
        print(f"\n[CHECK 2] performance_metrics count: {count} - {status}")
        print("    Note: performance_metrics may require frontend interaction to populate")

        if count > 0:
            rows = cursor.execute("""
                SELECT id, metric_type, metric_name, value, unit
                FROM performance_metrics
                ORDER BY ts DESC
                LIMIT 5
            """).fetchall()
            print("    Recent entries:")
            for row in rows:
                print(f"      {row[1]}/{row[2]} = {row[3]} {row[4]}")
    except sqlite3.OperationalError as e:
        print(f"[CHECK 2] performance_metrics: ERROR - {e}")

    # Check 3: gui_logs.profile_id column
    try:
        cursor.execute("SELECT profile_id FROM gui_logs LIMIT 1")
        print(f"\n[CHECK 3] gui_logs.profile_id column exists: PASS")

        # Check if any have profile_id populated
        count_with_profile = cursor.execute(
            "SELECT COUNT(*) FROM gui_logs WHERE profile_id IS NOT NULL"
        ).fetchone()[0]
        total = cursor.execute("SELECT COUNT(*) FROM gui_logs").fetchone()[0]
        print(f"    Logs with profile_id: {count_with_profile}/{total}")
        print("    Note: profile_id will populate after GUI usage on profile pages")
    except sqlite3.OperationalError as e:
        print(f"[CHECK 3] gui_logs.profile_id: ERROR - {e}")
        all_pass = False

    # Check 4: profile_lifecycle_events
    try:
        count = cursor.execute("SELECT COUNT(*) FROM profile_lifecycle_events").fetchone()[0]
        status = "PASS" if count > 0 else "FAIL"
        print(f"\n[CHECK 4] profile_lifecycle_events count: {count} - {status}")
    except sqlite3.OperationalError as e:
        print(f"[CHECK 4] profile_lifecycle_events: ERROR - {e}")

    # Check 5: error_summaries (reconciled)
    try:
        count = cursor.execute("SELECT COUNT(*) FROM error_summaries").fetchone()[0]
        status = "PASS" if count > 10 else "WARN"
        print(f"\n[CHECK 5] error_summaries count: {count} - {status}")
    except sqlite3.OperationalError as e:
        print(f"[CHECK 5] error_summaries: ERROR - {e}")

    conn.close()
    return all_pass


def export_api_logs_sample():
    """Export api_request_logs sample to TSV for evidence."""
    print("\n" + "=" * 60)
    print("EXPORTING EVIDENCE")
    print("=" * 60 + "\n")

    out_dir = Path("out/evidence")
    out_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Export api_request_logs sample
    try:
        cursor.execute("SELECT * FROM api_request_logs ORDER BY ts DESC LIMIT 20")
        rows = cursor.fetchall()
        cols = [d[0] for d in cursor.description]

        out_file = out_dir / "api_logs_verified.tsv"
        with open(out_file, "w", encoding="utf-8") as f:
            f.write("\t".join(cols) + "\n")
            for row in rows:
                f.write("\t".join(str(v) if v is not None else "" for v in row) + "\n")

        print(f"Exported: {out_file} ({len(rows)} rows)")
    except sqlite3.OperationalError as e:
        print(f"Could not export api_request_logs: {e}")
        # Create empty file
        out_file = out_dir / "api_logs_verified.tsv"
        with open(out_file, "w", encoding="utf-8") as f:
            f.write("# No api_request_logs data - backend may not be running\n")
        print(f"Created placeholder: {out_file}")

    conn.close()


def main():
    """Main entry point."""
    print("\n" + "#" * 60)
    print("# SUPER BROWSER OBSERVABILITY VERIFICATION")
    print("#" * 60 + "\n")

    # Generate traffic
    results = generate_traffic()

    # Check database
    db_ok = check_database()

    # Export evidence
    export_api_logs_sample()

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    api_ok = any(r[1] > 0 for r in results)
    if api_ok:
        print("\nAPI Connectivity: OK")
    else:
        print("\nAPI Connectivity: FAILED - Backend may not be running")
        print("  Start the backend with: python -m src.api.main")

    if db_ok:
        print("Database Checks: PASSED")
    else:
        print("Database Checks: SOME FAILURES (see above)")

    print("\nEvidence files in: out/evidence/")
    print("  - api_logs_verified.tsv")

    return 0 if (api_ok and db_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
