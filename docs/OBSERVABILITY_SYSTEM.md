# Super Browser Observability System Documentation

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Database Schema](#database-schema)
4. [Timestamp Units (Critical)](#timestamp-units-critical)
5. [Log Collection Systems](#log-collection-systems)
6. [Error Analysis Algorithms](#error-analysis-algorithms)
7. [Incident Detection System](#incident-detection-system)
8. [Error Aggregation Job](#error-aggregation-job)
9. [Reconciliation Process](#reconciliation-process)
10. [API Endpoints](#api-endpoints)
11. [Files Reference](#files-reference)
12. [Feature Coverage Matrix](#feature-coverage-matrix)
13. [Query Examples](#query-examples)
14. [Tools Reference](#tools-reference)
15. [Troubleshooting Guide](#troubleshooting-guide)
16. [Maintenance Tasks](#maintenance-tasks)

---

## Overview

The Super Browser Observability System provides comprehensive monitoring, logging, and error tracking across all application layers:

- **GUI Application** (React/TypeScript)
- **Backend Engine** (Python/FastAPI)
- **Browser Instances** (Chromium via Playwright)
- **Database** (SQLite)

### Key Capabilities

| Capability | Description |
|------------|-------------|
| Error Tracking | Automatic categorization, severity levels, resolution hints |
| Error Aggregation | MD5-based deduplication, occurrence counting, pattern detection |
| Incident Detection | Sliding-window spike detection with severity scoring |
| Performance Monitoring | Page load times, API latency, memory usage |
| Audit Trail | All profile and system actions logged |
| Session Tracking | User sessions with actions and errors |
| Lifecycle Events | Profile start/stop/crash events with triggers |
| Crash Detection | Browser crashes, page crashes, abnormal terminations |
| Feature Usage | Track which features are used and success rates |
| Correlation Tracking | Request/session correlation IDs across all logs |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           GUI Application                                │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐  │
│  │   gui-logger.ts  │  │  ErrorBoundary   │  │   axios.ts           │  │
│  │  - Console logs  │  │  - React errors  │  │  - API request logs  │  │
│  │  - Memory monitor│  │  - Component     │  │  - Response timing   │  │
│  │  - User actions  │  │    stack traces  │  │  - Correlation IDs   │  │
│  │  - Profile ID    │  │                  │  │  - Body omission     │  │
│  │    from URL      │  │                  │  │    for log endpoints │  │
│  └────────┬─────────┘  └────────┬─────────┘  └──────────┬───────────┘  │
│           │                     │                        │              │
│           └─────────────────────┴────────────────────────┘              │
│                                 │                                        │
│                    POST /api/v1/gui-logs/batch                          │
│                    POST /api/v1/observability/*                         │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         Backend Engine (FastAPI)                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐  │
│  │    logger.py     │  │  API Middleware  │  │  observability.py    │  │
│  │  - structlog     │  │  - Request timing│  │  - Performance       │  │
│  │  - File logging  │  │  - Error handling│  │  - Sessions          │  │
│  │  - Audit events  │  │  - api_request   │  │  - Features          │  │
│  │                  │  │    _logs writer  │  │                      │  │
│  └────────┬─────────┘  └────────┬─────────┘  └──────────┬───────────┘  │
│           │                     │                        │              │
│  ┌────────┴─────────────────────┴────────────────────────┴───────────┐  │
│  │                    Database Triggers (0020)                        │  │
│  │  - trg_run_insert_lifecycle: Auto-create lifecycle events         │  │
│  │  - trg_run_status_change_lifecycle: Track status changes          │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              SQLite Database                             │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────────────┐│
│  │  audit_events  │  │   gui_logs     │  │     browser_logs           ││
│  │  (SECONDS)     │  │   (MILLIS)     │  │     (MILLIS)               ││
│  ├────────────────┤  ├────────────────┤  ├────────────────────────────┤│
│  │ error_summaries│  │  run_instances │  │   api_request_logs         ││
│  │  (MILLIS)      │  │   (SECONDS)    │  │     (MILLIS)               ││
│  ├────────────────┤  ├────────────────┤  ├────────────────────────────┤│
│  │ user_sessions  │  │  feature_usage │  │  performance_metrics       ││
│  │                │  │                │  │     (MILLIS)               ││
│  ├────────────────┤  ├────────────────┤  ├────────────────────────────┤│
│  │ profile_       │  │ system_health_ │  │   api_metrics_hourly       ││
│  │ lifecycle_     │  │ metrics        │  │                            ││
│  │ events (MILLIS)│  │                │  │                            ││
│  └────────────────┘  └────────────────┘  └────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          Scheduled Jobs & Tools                          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐  │
│  │ aggregate_errors │  │ detect_incidents │  │ reconcile_error_     │  │
│  │ .py              │  │ .py              │  │ summaries.py         │  │
│  │ - MD5 hashing    │  │ - Sliding window │  │ - Find orphans       │  │
│  │ - Categorization │  │ - Spike detection│  │ - Fix mismatches     │  │
│  │ - Counting       │  │ - Health status  │  │ - Add missing        │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            File System Logs                              │
│        %ProgramData%\SuperBrowser\logs\engine.log (JSONL)               │
│        %ProgramData%\SuperBrowser\profiles\{id}\browser.log             │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Database Schema

### Current Table Statistics (Post-Reconciliation)

| Table | Row Count | Purpose |
|-------|-----------|---------|
| `gui_logs` | 5,801 | Frontend console logs, errors, network |
| `browser_logs` | 283 | Browser console and network logs |
| `audit_events` | 141 | Profile and system action audit trail |
| `run_instances` | 68 | Browser session run history |
| `error_summaries` | **65** | Aggregated error patterns (reconciled) |
| `profile_lifecycle_events` | **116** | Profile events (backfilled) |
| `profiles` | 7 | Profile configurations |
| `api_request_logs` | 0* | Detailed API request/response logs |
| `performance_metrics` | 0* | Performance measurements |
| `system_health_metrics` | 0 | System health snapshots |
| `api_metrics_hourly` | 0 | Aggregated API metrics |
| `user_sessions` | 0 | User session tracking |
| `feature_usage` | 0 | Feature usage analytics |

*Note: `api_request_logs` and `performance_metrics` populate when the backend receives traffic.*

---

## Timestamp Units (Critical)

**IMPORTANT:** The database uses **mixed timestamp units** across tables. Failing to account for this will result in incorrect joins and queries.

### Timestamp Unit Reference

| Table | Column(s) | Unit | Example Value |
|-------|-----------|------|---------------|
| `gui_logs` | `ts` | **MILLISECONDS** | `1769748455856` |
| `browser_logs` | `ts` | **MILLISECONDS** | `1769748455856` |
| `error_summaries` | `first_seen`, `last_seen` | **MILLISECONDS** | `1769734617582` |
| `profile_lifecycle_events` | `ts` | **MILLISECONDS** | `1769748104000` |
| `api_request_logs` | `ts` | **MILLISECONDS** | `1769748455856` |
| `performance_metrics` | `ts` | **MILLISECONDS** | `1769748455856` |
| `audit_events` | `ts` | **SECONDS** | `1769748109` |
| `run_instances` | `start_ts`, `end_ts` | **SECONDS** | `1769748104` |

### Conversion Rules

```sql
-- Convert SECONDS to MILLISECONDS (multiply by 1000)
SELECT ts * 1000 AS ts_ms FROM audit_events;
SELECT start_ts * 1000 AS start_ms FROM run_instances;

-- Convert MILLISECONDS to readable datetime
SELECT datetime(ts/1000, 'unixepoch') AS time FROM gui_logs;

-- Convert SECONDS to readable datetime
SELECT datetime(ts, 'unixepoch') AS time FROM audit_events;
```

### Join Example (Cross-Unit Tables)

```sql
-- Join gui_logs (ms) with run_instances (seconds)
-- Multiply run_instances timestamps by 1000
SELECT
    r.id AS run_id,
    r.profile_id,
    r.start_ts * 1000 AS run_start_ms,
    COUNT(g.id) AS gui_logs_in_session
FROM run_instances r
LEFT JOIN gui_logs g
    ON g.profile_id = r.profile_id
    AND g.ts >= r.start_ts * 1000
    AND g.ts <= COALESCE(r.end_ts, strftime('%s', 'now')) * 1000
GROUP BY r.id;
```

---

### Table: `audit_events`

**Purpose:** Immutable audit trail of all significant system actions.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | TEXT | NO (PK) | UUID primary key |
| `ts` | INTEGER | NO | Unix timestamp (**SECONDS**) |
| `event_type` | TEXT | NO | Event type (see below) |
| `actor` | TEXT | YES | Who triggered: 'api', 'cli', 'system' |
| `profile_id` | TEXT | YES | Associated profile UUID |
| `details_json` | TEXT | YES | JSON with additional context |
| `correlation_id` | TEXT | YES | Session correlation ID |
| `request_id` | TEXT | YES | Request correlation ID |

**Event Types:**
- `profile.create` - Profile created
- `profile.update` - Profile settings changed
- `profile.delete` - Profile deleted
- `profile.start` - Browser session started
- `profile.stop` - Browser session stopped
- `profile.clone` - Profile cloned
- `session.export` - Session data exported
- `session.restore` - Session data restored

**Indexes:**
- `idx_audit_ts` - Timestamp DESC
- `idx_audit_profile` - Profile ID
- `idx_audit_events_correlation` - Correlation ID (added in 0020)

---

### Table: `gui_logs`

**Purpose:** Frontend application logs including console, errors, network, and user actions.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | NO (PK) | Auto-increment ID |
| `ts` | INTEGER | NO | Unix timestamp (**MILLISECONDS**) |
| `level` | TEXT | NO | 'error', 'warn', 'info', 'debug' |
| `source` | TEXT | NO | Log source (see below) |
| `message` | TEXT | NO | Log message (max 10,000 chars) |
| `stack_trace` | TEXT | YES | Stack trace (max 50,000 chars) |
| `url` | TEXT | YES | Source URL |
| `line_number` | INTEGER | YES | Source line number |
| `column_number` | INTEGER | YES | Source column number |
| `user_agent` | TEXT | YES | Browser user agent |
| `details_json` | TEXT | YES | Additional JSON details |
| `correlation_id` | TEXT | YES | Session correlation ID |
| `error_category` | TEXT | YES | Error category (see below) |
| `error_severity` | TEXT | YES | 'critical', 'high', 'medium', 'low', 'info' |
| `user_action` | TEXT | YES | User action type |
| `component_name` | TEXT | YES | React component name |
| `profile_id` | TEXT | YES | Associated profile UUID (auto-extracted from URL) |
| `request_id` | TEXT | YES | API request ID |
| `duration_ms` | INTEGER | YES | Duration in milliseconds |
| `resolution_hint` | TEXT | YES | Suggested fix |

**Source Types:**
- `console` - Console.log/warn/error
- `error` - window.onerror
- `unhandledrejection` - Unhandled promise rejections
- `network` - Failed network requests
- `csp` - Content Security Policy violations
- `memory` - Memory warnings/errors
- `crash` - Page crash detection
- `user_action` - User interactions
- `api` - API request/response logs
- `performance` - Performance metrics
- `component` - React component errors

**Error Categories:**
- `network` - Network/API errors
- `validation` - Form validation errors
- `auth` - Authentication errors
- `runtime` - JavaScript runtime errors
- `memory` - Memory-related issues
- `render` - React rendering errors
- `state` - State management errors
- `navigation` - Router errors
- `resource` - Resource loading errors
- `unknown` - Uncategorized

**Indexes:**
- `idx_gui_logs_ts` - Timestamp DESC
- `idx_gui_logs_level` - Level
- `idx_gui_logs_source` - Source
- `idx_gui_logs_correlation` - Correlation ID
- `idx_gui_logs_error_category` - Error category
- `idx_gui_logs_profile` - Profile ID

---

### Table: `browser_logs`

**Purpose:** Chromium browser instance console and network logs.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | NO (PK) | Auto-increment ID |
| `run_id` | TEXT | NO | Run instance UUID |
| `profile_id` | TEXT | YES | Profile UUID |
| `ts` | INTEGER | NO | Unix timestamp (**MILLISECONDS**) |
| `log_type` | TEXT | NO | 'console', 'network', 'error' |
| `level` | TEXT | YES | 'error', 'warning', 'info', 'debug' |
| `message` | TEXT | YES | Log message |
| `url` | TEXT | YES | Page or resource URL |
| `method` | TEXT | YES | HTTP method for network logs |
| `status_code` | INTEGER | YES | HTTP status code |
| `resource_type` | TEXT | YES | Resource type (script, image, etc.) |
| `duration_ms` | INTEGER | YES | Request duration |
| `size_bytes` | INTEGER | YES | Response size |
| `details_json` | TEXT | YES | Additional JSON details |
| `correlation_id` | TEXT | YES | Correlation ID |

**Indexes:**
- `idx_browser_logs_ts` - Timestamp DESC
- `idx_browser_logs_run` - Run ID
- `idx_browser_logs_profile` - Profile ID
- `idx_browser_logs_level` - Level
- `idx_browser_logs_correlation` - Correlation ID (added in 0020)

---

### Table: `error_summaries`

**Purpose:** Aggregated error patterns for quick issue identification.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | NO (PK) | Auto-increment ID |
| `error_hash` | TEXT | NO (UNIQUE) | MD5 hash (first 16 hex chars) of normalized message |
| `error_category` | TEXT | NO | Error category |
| `error_severity` | TEXT | NO | Error severity |
| `first_message` | TEXT | NO | First occurrence message (up to 2000 chars) |
| `resolution_hint` | TEXT | YES | Suggested resolution |
| `occurrence_count` | INTEGER | NO | Total occurrences |
| `first_seen` | INTEGER | NO | First occurrence timestamp (**MILLISECONDS**) |
| `last_seen` | INTEGER | NO | Most recent timestamp (**MILLISECONDS**) |
| `last_correlation_id` | TEXT | YES | Most recent correlation ID |
| `last_profile_id` | TEXT | YES | Most recent profile ID |
| `is_resolved` | INTEGER | NO | 0=active, 1=resolved |
| `resolved_at` | INTEGER | YES | Resolution timestamp |
| `resolution_notes` | TEXT | YES | How it was resolved |
| `affected_components` | TEXT | YES | JSON array of component names |
| `affected_urls` | TEXT | YES | JSON array of URLs |

**Indexes:**
- `idx_error_summaries_hash` - Error hash (unique)
- `idx_error_summaries_category` - Error category
- `idx_error_summaries_severity` - Severity
- `idx_error_summaries_last_seen` - Last seen DESC
- `idx_error_summaries_unresolved` - is_resolved + last_seen
- `idx_error_summaries_count` - Occurrence count DESC
- `idx_error_summaries_correlation` - Correlation ID (added in 0020)

---

### Table: `run_instances`

**Purpose:** Browser session execution history.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | TEXT | NO (PK) | Run UUID |
| `profile_id` | TEXT | YES | Profile UUID |
| `pid` | INTEGER | YES | Browser process ID |
| `status` | TEXT | YES | 'starting', 'running', 'stopped', 'crashed' |
| `start_ts` | INTEGER | YES | Start timestamp (**SECONDS**) |
| `end_ts` | INTEGER | YES | End timestamp (**SECONDS**) |
| `log_path` | TEXT | YES | Path to browser log file |
| `error_message` | TEXT | YES | Error if crashed |

**Triggers (Migration 0020):**
- `trg_run_insert_lifecycle` - Creates lifecycle event on INSERT
- `trg_run_status_change_lifecycle` - Creates lifecycle event on status UPDATE

---

### Table: `api_request_logs`

**Purpose:** Detailed API request/response logging from FastAPI middleware.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | NO (PK) | Auto-increment ID |
| `request_id` | TEXT | NO | Unique request ID |
| `correlation_id` | TEXT | YES | Session correlation ID (from X-Correlation-ID header) |
| `ts` | INTEGER | NO | Timestamp (**MILLISECONDS**) |
| `method` | TEXT | NO | HTTP method |
| `path` | TEXT | NO | API endpoint path |
| `profile_id` | TEXT | YES | Associated profile ID |
| `status_code` | INTEGER | YES | HTTP response status |
| `duration_ms` | INTEGER | YES | Request duration |
| `request_size` | INTEGER | YES | Request body size |
| `response_size` | INTEGER | YES | Response body size |
| `error_message` | TEXT | YES | Error message if failed |
| `error_category` | TEXT | YES | Error category |
| `client_ip` | TEXT | YES | Client IP address |
| `user_agent` | TEXT | YES | Client user agent |

**Note:** Populated by `api_request_logging_middleware` in `src/api/main.py`. Skips logging for `/static`, `/health`, `/gui-logs`, `/observability` endpoints.

---

### Table: `profile_lifecycle_events`

**Purpose:** Detailed profile lifecycle tracking (auto-populated by triggers).

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | NO (PK) | Auto-increment ID |
| `ts` | INTEGER | NO | Timestamp (**MILLISECONDS**) |
| `profile_id` | TEXT | NO | Profile UUID |
| `event_type` | TEXT | NO | 'start', 'stop', 'crash', 'stop_failed' |
| `event_category` | TEXT | NO | 'lifecycle', 'config', 'extension', 'browser' |
| `severity` | TEXT | YES | 'info', 'warning', 'error', 'critical' |
| `description` | TEXT | YES | Event description |
| `previous_value` | TEXT | YES | Previous value (for changes) |
| `new_value` | TEXT | YES | New value (for changes) |
| `run_id` | TEXT | YES | Run instance ID |
| `browser_pid` | INTEGER | YES | Browser process ID |
| `exit_code` | INTEGER | YES | Exit code (for stops/crashes) |
| `crash_reason` | TEXT | YES | Crash reason |
| `details_json` | TEXT | YES | Additional details |

---

### Table: `performance_metrics`

**Purpose:** Performance measurements from GUI and backend.

| Column | Type | Nullable | Description |
|--------|------|----------|-------------|
| `id` | INTEGER | NO (PK) | Auto-increment ID |
| `ts` | INTEGER | NO | Timestamp (**MILLISECONDS**) |
| `metric_type` | TEXT | NO | 'page_load', 'api_latency', 'render_time', 'memory' |
| `metric_name` | TEXT | NO | Specific metric name |
| `value` | REAL | NO | Metric value |
| `unit` | TEXT | NO | 'ms', 'bytes', 'percent' |
| `source` | TEXT | YES | 'gui', 'engine', 'browser' |
| `profile_id` | TEXT | YES | Profile ID |
| `correlation_id` | TEXT | YES | Correlation ID |
| `page_url` | TEXT | YES | Page URL |
| `component_name` | TEXT | YES | Component name |
| `details_json` | TEXT | YES | Additional details |

---

## Log Collection Systems

### 1. GUI Logger (`gui/src/lib/gui-logger.ts`)

**Initialization:**
```typescript
import { initGUILogger } from '@/lib/gui-logger';

// In App.tsx or main.tsx
initGUILogger({
  captureConsole: true,
  captureErrors: true,
  captureNetwork: true,
  captureMemory: true,
  captureUserActions: true,
  captureAPIDetails: true,
});
```

**Features:**
- Console method interception (log, warn, error, debug)
- Global error handler (window.onerror)
- Unhandled promise rejection capture
- Network request monitoring via PerformanceObserver
- CSP violation detection
- Memory pressure monitoring
- Crash detection via sessionStorage
- User action tracking (clicks, navigation)
- API request/response logging
- **Automatic profile_id extraction from URL** (e.g., `/profiles/{uuid}`)

**Profile ID Extraction:**
```typescript
// Automatically extracts profile UUID from URL pattern:
// /profiles/86ceaf26-4498-4541-a508-9da573d2df11
function getProfileIdFromUrl(): string | undefined {
  const match = window.location.pathname.match(
    /profiles\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/i
  );
  return match ? match[1] : undefined;
}
```

**Batch Processing:**
- Logs buffered in memory (max 100 entries)
- Sent to backend every 5 seconds or when buffer reaches 10 entries
- Critical errors sent immediately
- Failed sends retry on next batch
- Body omitted for `/gui-logs` endpoints to prevent recursive logging

### 2. API Request Logging Middleware (`src/api/main.py`)

**Features:**
- Logs all API requests to `api_request_logs` table
- Captures: request_id, correlation_id, method, path, status_code, duration_ms
- Extracts correlation_id from `X-Correlation-ID` or `X-Request-ID` headers
- Skips logging for: `/static`, `/health`, `/gui-logs`, `/observability`

**Middleware Code:**
```python
@app.middleware("http")
async def api_request_logging_middleware(request: Request, call_next):
    # Skip certain endpoints
    skip_paths = ["/static", "/health", "/gui-logs", "/observability"]
    if any(request.url.path.startswith(p) for p in skip_paths):
        return await call_next(request)

    # Extract correlation IDs from headers
    correlation_id = request.headers.get("x-correlation-id")
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())

    # ... timing and logging logic
```

### 3. Database Triggers (Migration 0020)

**Auto-Generated Lifecycle Events:**

```sql
-- Trigger: On INSERT to run_instances
CREATE TRIGGER trg_run_insert_lifecycle
AFTER INSERT ON run_instances
BEGIN
    INSERT INTO profile_lifecycle_events (
        ts, profile_id, event_type, event_category,
        severity, run_id, browser_pid
    ) VALUES (
        NEW.start_ts * 1000,  -- Convert seconds to milliseconds
        NEW.profile_id,
        'start',
        'lifecycle',
        'info',
        NEW.id,
        NEW.pid
    );
END;

-- Trigger: On UPDATE to run_instances (status changes)
CREATE TRIGGER trg_run_status_change_lifecycle
AFTER UPDATE OF status ON run_instances
WHEN NEW.status != OLD.status
BEGIN
    INSERT INTO profile_lifecycle_events (...)
    -- Creates 'stop', 'crash', or 'stop_failed' events
END;
```

---

## Error Analysis Algorithms

### 1. Error Normalization Algorithm

```
Input: Error message (string)
Output: Normalized message (string, max 500 chars)

Steps:
1. Convert to lowercase
2. Replace UUIDs with placeholder:
   s/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/<uuid>/gi
3. Replace standalone numbers with placeholder:
   s/\b\d+\b/<n>/g
4. Replace port numbers:
   s/:\d+/:<n>/g
5. Replace path numbers:
   s/\/\d+/\/<n>/g
6. Truncate to 500 characters
7. Strip whitespace

Example:
  "Failed to load profile abc123-def456-ghi789-jkl012-mno345 at line 42"
  → "failed to load profile <uuid> at line <n>"
```

### 2. Error Hash Algorithm (MD5-First-16)

```
Input: Normalized error message
Output: 16-character hex hash

Steps:
1. Encode normalized message as UTF-8
2. Compute MD5 hash
3. Return first 16 hex characters

Example:
  "failed to load profile <uuid>"
  → MD5("failed to load profile <uuid>")
  → "a1b2c3d4e5f67890abcdef1234567890"
  → "a1b2c3d4e5f67890"

Code:
  import hashlib
  def compute_error_hash(normalized_message: str) -> str:
      if not normalized_message:
          return "0" * 16
      md5_hash = hashlib.md5(normalized_message.encode('utf-8'))
      return md5_hash.hexdigest()[:16]
```

### 3. Error Categorization Algorithm

```
Input: Error message + Stack trace
Output: { category, severity, resolution_hint }

Pattern Matching Order:
1. NETWORK PATTERNS:
   - /network error|failed to fetch|xmlhttprequest/ → network, high
   - /timeout|timed out/ → network, medium
   - /cors|cross-origin/ → network, high
   - /401|unauthorized/ → auth, high
   - /403|forbidden/ → auth, high
   - /404|not found/ → network, medium
   - /409|conflict/ → validation, medium
   - /500|internal server/ → network, critical

2. MEMORY PATTERNS:
   - /out of memory|heap|oom/ → memory, critical
   - /memory leak/ → memory, high

3. RENDER PATTERNS:
   - /react|render|component|jsx/ → render, high
   - /hydration/ → render, medium

4. VALIDATION PATTERNS:
   - /validation|invalid|required/ → validation, low
   - /type error|cannot read|undefined/ → runtime, high

5. DEFAULT:
   - No match → unknown, medium

Code Location: gui/src/lib/gui-logger.ts (ERROR_PATTERNS array)
```

### 4. Crash Detection Algorithm

```
On Page Load:
1. Check sessionStorage for 'sb_gui_session_active' flag
2. If flag exists AND page is loading fresh:
   - Previous session didn't exit cleanly → CRASH DETECTED
   - Read 'sb_gui_last_page' for crash location
   - Read 'sb_gui_last_memory' for memory state at crash
   - If memory.usagePercent > 95% → reason = "LIKELY_OUT_OF_MEMORY"
   - Else → reason = "UNKNOWN_CRASH"
3. Log crash event with source='crash'
4. Clear flags
5. Set 'sb_gui_session_active' = true

On Clean Exit (beforeunload):
1. Clear 'sb_gui_session_active'
2. Clear 'sb_gui_last_page'
3. Clear 'sb_gui_last_memory'

Memory Tracking (every 10 seconds):
1. If performance.memory available:
   - Store current memory state to 'sb_gui_last_memory'
   - Update 'sb_gui_last_page' with current URL
```

---

## Incident Detection System

### Overview

The incident detection system (`src/observability/detect_incidents.py`) implements a sliding-window spike detection algorithm that analyzes error patterns and alerts on anomalies.

### Detection Algorithm

```
Input:
  - window_minutes: Time window to analyze (default: 60)
  - threshold_score: Minimum score to report (default: 10.0)

Output:
  - DetectionReport with anomalies and health status

Algorithm:
1. Query gui_logs for errors in time window (WHERE ts > now - window)
2. Group by error pattern and category
3. For each group, compute severity score:

   score = count * category_weight * session_factor

   Where:
   - category_weight = {
       memory: 2.0,      # Memory issues most severe
       auth: 1.5,        # Auth failures important
       runtime: 1.3,     # Runtime errors affect functionality
       network: 1.0,     # Network errors common
       validation: 0.8,  # Often user mistakes
       render: 1.1,      # UX impact
       unknown: 1.0
     }
   - session_factor = 1 + (distinct_sessions * 0.5)
     # Errors across many sessions are worse

4. Determine severity level:
   - CRITICAL: score > 100 OR (memory errors with count > 5)
   - WARNING: score > 30 OR (auth/runtime with count > 10)
   - INFO: all others above threshold

5. Determine overall health status:
   - CRITICAL: any CRITICAL anomalies
   - DEGRADED: > 3 WARNING anomalies OR > 100 total errors
   - HEALTHY: otherwise
```

### Running Detection

```bash
# Single run (60-minute window)
python -m src.observability.detect_incidents

# Custom window and threshold
python -m src.observability.detect_incidents --window 15 --threshold 5

# Continuous monitoring (every 60 seconds)
python -m src.observability.detect_incidents --continuous --interval 60

# Export report to JSON
python -m src.observability.detect_incidents --output report.json
```

### Sample Output

```
======================================================================
INCIDENT DETECTION REPORT
======================================================================

Analysis window: 60 minutes
Start: 2026-01-30T04:00:00
End:   2026-01-30T05:00:00
Threshold score: 10.0

----------------------------------------------------------------------
STATUS       SCORE  COUNT  SESS  CATEGORY / ERROR
----------------------------------------------------------------------
[CRITICAL] 1747.5   1165     1  network: xmlhttprequest: http://localhost:8765/api/v1/profi...
[CRITICAL] 1093.5    729     1  network: xmlhttprequest: http://localhost:8765/api/v1/gui-l...
[WARNING ]   64.5     43     1  network: xmlhttprequest: http://localhost:8765/api/v1/dns-r...
[INFO    ]    9.0      6     1  validation: Failed to update profile: Request failed with stat...
----------------------------------------------------------------------

SUMMARY:
  Total errors in window: 2202
  Unique error patterns: 46
  Anomalies detected: 18
    - CRITICAL: 3
    - WARNING:  4
    - INFO:     11

  SYSTEM HEALTH: CRITICAL

  ACTION REQUIRED: Investigate critical errors immediately!
```

---

## Error Aggregation Job

### Overview

The error aggregation job (`src/jobs/aggregate_errors.py`) scans `gui_logs` for errors, normalizes messages, computes hashes, and maintains the `error_summaries` table.

### Algorithm

```
1. Fetch all gui_logs WHERE level IN ('error', 'warn', 'warning')
2. For each log:
   a. Normalize message (lowercase, replace UUIDs/numbers)
   b. Compute MD5-first-16 hash
   c. Categorize error (network/auth/memory/etc)
   d. Determine severity
   e. Aggregate into hash buckets:
      - count++
      - update first_seen/last_seen
      - track affected URLs and components

3. For each unique hash:
   a. If exists in error_summaries:
      - UPDATE occurrence_count, last_seen, etc
   b. Else:
      - INSERT new summary row

4. Return statistics
```

### Running Aggregation

```bash
# Full aggregation (all logs)
python -m src.jobs.aggregate_errors

# Only last 24 hours
python -m src.jobs.aggregate_errors --since-hours 24

# Dry run (don't write to database)
python -m src.jobs.aggregate_errors --dry-run
```

---

## Reconciliation Process

### Overview

The reconciliation script (`tools/reconcile_error_summaries.py`) ensures `error_summaries` accurately reflects `gui_logs` by:
1. Finding orphaned summaries (in summaries but no matching logs)
2. Finding missing summaries (in logs but not in summaries)
3. Fixing count mismatches

### Running Reconciliation

```bash
# Dry run (report only)
python tools/reconcile_error_summaries.py \
    --db "C:\ProgramData\SuperBrowser\data\superbrowser.sqlite" \
    --out out/evidence

# Fix mode (apply changes)
python tools/reconcile_error_summaries.py \
    --db "C:\ProgramData\SuperBrowser\data\superbrowser.sqlite" \
    --out out/evidence \
    --fix
```

### Output Files

| File | Description |
|------|-------------|
| `reconciliation_report.json` | Full reconciliation details |
| `error_summaries_before.tsv` | Summaries before reconciliation |
| `error_summaries_after.tsv` | Summaries after reconciliation |
| `reconciliation_run.log` | Execution log |

### Sample Report

```json
{
  "timestamp": "2026-01-30T05:30:00Z",
  "total_error_logs": 2202,
  "computed_unique_hashes": 65,
  "existing_summaries": 11,
  "orphaned_summaries": [
    {"error_hash": "2c8f1161af201915", "reason": "No matching gui_logs found"}
  ],
  "missing_from_summaries": [
    {"error_hash": "9091e068d14d39ed", "computed_count": 747}
  ],
  "count_mismatches": [
    {"error_hash": "a7e767ecfb185be4", "summary_count": 1, "computed_count": 3}
  ],
  "rows_fixed": 70
}
```

---

## API Endpoints

### GUI Logs API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/gui-logs` | Submit single log entry |
| POST | `/api/v1/gui-logs/batch` | Submit multiple log entries |
| GET | `/api/v1/gui-logs` | Query logs with filters |
| GET | `/api/v1/gui-logs/summary` | Get log statistics |
| GET | `/api/v1/gui-logs/errors` | Get error summaries |
| POST | `/api/v1/gui-logs/errors/{hash}/resolve` | Mark error resolved |
| GET | `/api/v1/gui-logs/correlation/{id}` | Get logs by correlation ID |
| GET | `/api/v1/gui-logs/profile/{id}` | Get logs by profile ID |
| POST | `/api/v1/gui-logs/cleanup` | Delete old logs |
| DELETE | `/api/v1/gui-logs` | Clear all logs |

### Browser Logs API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/browser-logs` | Query browser logs |
| GET | `/api/v1/browser-logs/run/{run_id}` | Get logs for specific run |

### Observability API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/observability/metrics` | Record performance metric |
| POST | `/api/v1/observability/metrics/batch` | Record multiple metrics |
| GET | `/api/v1/observability/metrics` | Query metrics |
| GET | `/api/v1/observability/metrics/aggregated` | Get aggregated stats |
| POST | `/api/v1/observability/lifecycle` | Record lifecycle event |
| GET | `/api/v1/observability/lifecycle` | Query lifecycle events |
| GET | `/api/v1/observability/lifecycle/crashes` | Get crash summary |
| POST | `/api/v1/observability/health/snapshot` | Record health snapshot |
| GET | `/api/v1/observability/health` | Get current health |
| GET | `/api/v1/observability/health/history` | Get health history |
| GET | `/api/v1/observability/api-metrics` | Get hourly API metrics |
| GET | `/api/v1/observability/api-metrics/summary` | Get endpoint summary |
| POST | `/api/v1/observability/sessions` | Record session event |
| GET | `/api/v1/observability/sessions/active` | Get active sessions |
| GET | `/api/v1/observability/sessions/stats` | Get session statistics |
| POST | `/api/v1/observability/features` | Record feature usage |
| GET | `/api/v1/observability/features/stats` | Get feature stats |
| GET | `/api/v1/observability/features/popular` | Get popular features |
| GET | `/api/v1/observability/dashboard` | Get dashboard summary |

---

## Files Reference

### GUI Files

| File | Purpose |
|------|---------|
| `gui/src/lib/gui-logger.ts` | Main GUI logging module with profile_id extraction |
| `gui/src/lib/axios.ts` | API client with request logging and body omission |
| `gui/src/components/ErrorBoundary.tsx` | React error boundary |
| `gui/src/hooks/use-toast.ts` | Toast notifications |

### Backend Files

| File | Purpose |
|------|---------|
| `src/logging/logger.py` | Structured logging configuration |
| `src/db/gui_logs_repository.py` | GUI logs database operations |
| `src/db/browser_logs_repository.py` | Browser logs database operations |
| `src/db/audit_repository.py` | Audit events database operations |
| `src/db/observability_repository.py` | Observability metrics operations |
| `src/db/api_request_repository.py` | API request logs operations |
| `src/api/routes/gui_logs.py` | GUI logs API endpoints |
| `src/api/routes/browser_logs.py` | Browser logs API endpoints |
| `src/api/routes/observability.py` | Observability API endpoints |
| `src/api/main.py` | API middleware (metrics, request logging) |
| `src/jobs/aggregate_errors.py` | Error aggregation job |
| `src/observability/detect_incidents.py` | Incident detection algorithm |

### Tools

| File | Purpose |
|------|---------|
| `tools/reconcile_error_summaries.py` | Reconcile error_summaries with gui_logs |
| `tools/verify_observability.py` | Verify observability pipeline |
| `tools/analyze_observability.py` | Analyze observability data |
| `tools/detect_errors.py` | Standalone error detection script |

### Database Migrations

| File | Purpose |
|------|---------|
| `src/db/migrations/0010_create_audit_events.sql` | Audit events table |
| `src/db/migrations/0016_create_browser_logs.sql` | Browser logs table |
| `src/db/migrations/0017_create_gui_logs.sql` | GUI logs table |
| `src/db/migrations/0018_enhance_logging.sql` | Enhanced logging fields |
| `src/db/migrations/0019_add_observability_tables.sql` | Observability tables |
| `src/db/migrations/0020_add_lifecycle_triggers.sql` | Lifecycle triggers and correlation indexes |

---

## Tools Reference

### 1. Reconciliation Tool

```bash
# Check for discrepancies (dry run)
python tools/reconcile_error_summaries.py \
    --db "C:\ProgramData\SuperBrowser\data\superbrowser.sqlite" \
    --out out/evidence

# Apply fixes
python tools/reconcile_error_summaries.py \
    --db "C:\ProgramData\SuperBrowser\data\superbrowser.sqlite" \
    --out out/evidence \
    --fix
```

### 2. Incident Detection Tool

```bash
# Single detection run
python -m src.observability.detect_incidents

# Continuous monitoring
python -m src.observability.detect_incidents --continuous --interval 60

# Custom parameters
python -m src.observability.detect_incidents \
    --window 15 \
    --threshold 5 \
    --output report.json
```

### 3. Verification Tool

```bash
# Verify observability pipeline
python tools/verify_observability.py
```

### 4. Error Aggregation Job

```bash
# Run aggregation
python -m src.jobs.aggregate_errors

# With time filter
python -m src.jobs.aggregate_errors --since-hours 24

# Dry run
python -m src.jobs.aggregate_errors --dry-run
```

---

## Query Examples

### Find Recent Errors (with proper timestamp handling)

```sql
SELECT
    datetime(ts/1000, 'unixepoch', 'localtime') as time,
    level, source, error_category, error_severity,
    substr(message, 1, 100) as message
FROM gui_logs
WHERE level = 'error'
ORDER BY ts DESC
LIMIT 20;
```

### Get Error Summary by Category

```sql
SELECT
    error_category,
    COUNT(*) as count,
    COUNT(DISTINCT correlation_id) as sessions_affected
FROM gui_logs
WHERE level = 'error'
  AND ts > (strftime('%s', 'now') - 86400) * 1000  -- Last 24 hours in ms
GROUP BY error_category
ORDER BY count DESC;
```

### Join GUI Logs with Run Instances (Cross-Unit)

```sql
-- Note: run_instances uses SECONDS, gui_logs uses MILLISECONDS
SELECT
    r.id AS run_id,
    r.profile_id,
    r.status,
    datetime(r.start_ts, 'unixepoch') AS run_start,
    COUNT(g.id) AS error_count
FROM run_instances r
LEFT JOIN gui_logs g
    ON g.profile_id = r.profile_id
    AND g.level = 'error'
    AND g.ts >= r.start_ts * 1000  -- Convert seconds to ms
    AND g.ts <= COALESCE(r.end_ts, strftime('%s', 'now')) * 1000
GROUP BY r.id
ORDER BY r.start_ts DESC
LIMIT 10;
```

### Profile Lifecycle Timeline

```sql
SELECT
    datetime(ts/1000, 'unixepoch', 'localtime') as time,
    event_type,
    severity,
    run_id,
    browser_pid,
    exit_code,
    crash_reason
FROM profile_lifecycle_events
WHERE profile_id = '86ceaf26-4498-4541-a508-9da573d2df11'
ORDER BY ts DESC
LIMIT 50;
```

### Top Error Patterns (from error_summaries)

```sql
SELECT
    error_hash,
    error_category,
    error_severity,
    occurrence_count,
    datetime(last_seen/1000, 'unixepoch', 'localtime') as last_seen,
    substr(first_message, 1, 80) as message,
    resolution_hint
FROM error_summaries
WHERE is_resolved = 0
ORDER BY occurrence_count DESC
LIMIT 20;
```

### Correlation Trace (All Events for a Session)

```sql
-- Get all events for a correlation ID across tables
SELECT 'gui_log' as source, ts, level, message
FROM gui_logs WHERE correlation_id = ?
UNION ALL
SELECT 'browser_log', ts, level, message
FROM browser_logs WHERE correlation_id = ?
UNION ALL
SELECT 'audit', ts * 1000, event_type, details_json  -- Convert seconds to ms
FROM audit_events WHERE correlation_id = ?
ORDER BY ts ASC;
```

---

## Troubleshooting Guide

### Issue: "Out of Memory" Page Crashes

**How to Identify:**
```sql
SELECT
    datetime(ts/1000, 'unixepoch', 'localtime') as time,
    message,
    json_extract(details_json, '$.usagePercent') as memory_percent,
    json_extract(details_json, '$.reason') as crash_reason
FROM gui_logs
WHERE source IN ('crash', 'memory')
ORDER BY ts DESC LIMIT 10;
```

**Common Causes:**
1. Memory usage > 85% (check `details_json` for `usagePercent`)
2. Many profiles open simultaneously
3. Long-running session without refresh

**Resolution:**
- Reduce number of open profiles
- Restart application periodically
- Close unused browser tabs

---

### Issue: Profile Won't Start (409 Error)

**How to Identify:**
```sql
SELECT
    datetime(ts/1000, 'unixepoch', 'localtime') as time,
    message,
    profile_id
FROM gui_logs
WHERE message LIKE '%409%' OR message LIKE '%PROFILE_LOCKED%'
ORDER BY ts DESC LIMIT 10;
```

**Common Causes:**
1. Profile already running
2. Profile locked by crashed session
3. Stale lock file

**Resolution:**
- Check `run_instances` for running profiles
- Engine automatically cleans stale locks on startup
- Manually delete lock file if needed

---

### Issue: High Error Rate (Backend Down)

**How to Identify:**
```sql
-- Check for XHR errors to localhost
SELECT
    substr(message, 1, 80) as error,
    COUNT(*) as count
FROM gui_logs
WHERE level = 'error'
  AND message LIKE '%xmlhttprequest%localhost%'
  AND ts > (strftime('%s', 'now') - 3600) * 1000  -- Last hour
GROUP BY substr(message, 1, 80)
ORDER BY count DESC;
```

**Resolution:**
- Start the backend: `python -m src.api.main`
- Check port 8765 is available
- Review engine.log for startup errors

---

### Issue: Timestamp Mismatch in Queries

**Symptoms:**
- Joins return no results
- Time ranges don't match expected data

**Diagnosis:**
```sql
-- Check timestamp ranges across tables
SELECT 'gui_logs' as tbl, MIN(ts) as min_ts, MAX(ts) as max_ts, 'ms' as unit FROM gui_logs
UNION ALL
SELECT 'audit_events', MIN(ts), MAX(ts), 'sec' FROM audit_events
UNION ALL
SELECT 'run_instances', MIN(start_ts), MAX(start_ts), 'sec' FROM run_instances;
```

**Resolution:**
- Always multiply `audit_events.ts` and `run_instances.start_ts/end_ts` by 1000 when joining with ms tables
- Use the [Timestamp Units](#timestamp-units-critical) reference

---

## Maintenance Tasks

### Daily

- [ ] Run incident detection: `python -m src.observability.detect_incidents`
- [ ] Monitor error_summaries for new critical errors
- [ ] Check system health for resource issues

### Weekly

- [ ] Run reconciliation: `python tools/reconcile_error_summaries.py --fix`
- [ ] Cleanup old gui_logs (> 7 days)
- [ ] Review and resolve error_summaries
- [ ] Analyze feature_usage trends

### Monthly

- [ ] Archive audit_events to external storage
- [ ] Review api_metrics_hourly for capacity planning
- [ ] Update error pattern database
- [ ] Generate observability report

### Scheduled Job Setup (Optional)

```bash
# Windows Task Scheduler - Daily Detection
schtasks /create /tn "SuperBrowser-Detection" /tr "python -m src.observability.detect_incidents --output C:\logs\detection.json" /sc daily /st 09:00

# Windows Task Scheduler - Weekly Reconciliation
schtasks /create /tn "SuperBrowser-Reconcile" /tr "python tools/reconcile_error_summaries.py --fix --db C:\ProgramData\SuperBrowser\data\superbrowser.sqlite --out C:\logs" /sc weekly /d MON /st 03:00
```

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-01-30 | Initial observability system |
| 1.1 | 2026-01-30 | Added error categorization, correlation IDs |
| 1.2 | 2026-01-30 | Added performance metrics, session tracking |
| 1.3 | 2026-01-30 | Added lifecycle triggers (migration 0020) |
| 1.4 | 2026-01-30 | Added incident detection system |
| **1.5** | **2026-01-30** | **Major update:** Error aggregation job, reconciliation tool, profile_id auto-extraction, timestamp unit documentation, API request logging middleware |

---

## Appendix: Evidence Files

The observability audit produces the following evidence files in `out/evidence/`:

| File | Description |
|------|-------------|
| `table_counts_before.tsv` | Table row counts before fixes |
| `table_counts_after.tsv` | Table row counts after fixes |
| `error_summaries_before.tsv` | Error summaries before reconciliation |
| `error_summaries_after.tsv` | Error summaries after reconciliation |
| `reconciliation_report.json` | Full reconciliation details |
| `reconciliation_run.log` | Reconciliation execution log |
| `profile_lifecycle_events_sample.tsv` | Sample lifecycle events |
| `correlation_sample.tsv` | Timestamp unit comparison evidence |
| `detection_report.json` | Incident detection results |
| `api_logs_verified.tsv` | API request logs sample |
| `evidence_manifest.json` | SHA256 checksums for all files |

---

*Last Updated: 2026-01-30*
*Documentation Version: 1.5*
