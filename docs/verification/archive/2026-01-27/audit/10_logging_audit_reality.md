# Logging and Audit Reality Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Logging Infrastructure

### Logger Module (src/logging/logger.py)

**Status:** IMPLEMENTED

```python
# Key components found:
def setup_logging(level="INFO", json_output=True, log_to_file=True)
def get_logger(name=None) -> structlog.stdlib.BoundLogger
def log_audit_event(event_type, actor, profile_id=None, details=None)
```

### Configuration
| Setting | Value |
|---------|-------|
| Format | JSON Lines (JSONL) |
| Library | structlog 24.4.0 |
| File output | `%ProgramData%\SuperBrowser\logs\engine.log` |
| Console output | stdout |
| Timestamp | Unix epoch milliseconds |

### Log Entry Schema
```python
class LogEntry:
    ts: int           # Unix timestamp
    level: str        # DEBUG, INFO, WARN, ERROR
    service: str      # Default: "engine"
    event: str        # Event name
    run_id: str | None
    profile_id: str | None
    msg: str
    meta: dict | None
```

## 2. Audit Events

### Database Table EXISTS

```sql
-- Migration 0010_create_audit_events.sql
CREATE TABLE IF NOT EXISTS audit_events (
    id TEXT PRIMARY KEY,
    ts INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    profile_id TEXT,
    details_json TEXT
);
```

**Indexes:**
- `idx_audit_ts` on `ts`
- `idx_audit_profile` on `profile_id`

### Audit Function EXISTS But NEVER CALLED

```python
# src/logging/logger.py:144-168
def log_audit_event(
    event_type: str,
    actor: str,
    profile_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """
    Log an audit event.
    These events are stored both in logs and the audit_events database table.
    """
    logger = get_logger("audit")
    logger.info(
        "audit_event",
        event_type=event_type,
        actor=actor,
        profile_id=profile_id,
        details=details or {},
    )
```

### Search Results

```bash
# Search for callers of log_audit_event
grep -rn "log_audit_event(" src/
# Result: Only the definition in logger.py:144
```

**CRITICAL:** Function is defined but NEVER imported or called anywhere!

### Search for INSERT to audit_events

```bash
grep -rn "INSERT.*audit_events" src/
# Result: No files found
```

**CRITICAL:** No code writes to audit_events table!

## 3. API Endpoints

### /api/v1/logs

```python
# src/api/routes/logs.py:69-100
@router.get("/logs", response_model=LogsResponse)
async def query_logs(...) -> LogsResponse:
    # TODO: Implement log file reading in M1/M2
    # For now, return empty response
    return LogsResponse(
        logs=[],
        total=0,
        has_more=False,
    )
```

**Status:** STUB - Returns empty list

### /api/v1/audit

```python
# src/api/routes/logs.py:103-134
@router.get("/audit", response_model=AuditResponse)
async def query_audit(...) -> AuditResponse:
    # TODO: Implement database query in M1
    # For now, return empty response
    return AuditResponse(
        events=[],
        total=0,
        has_more=False,
    )
```

**Status:** STUB - Returns empty list

## 4. Runtime Verification

### Logs Endpoint
```bash
curl -H "X-Local-Token: local-token-placeholder" http://127.0.0.1:8765/api/v1/logs
# Response: {"logs": [], "total": 0, "has_more": false}
```

### Audit Endpoint
```bash
curl -H "X-Local-Token: local-token-placeholder" http://127.0.0.1:8765/api/v1/audit
# Response: {"events": [], "total": 0, "has_more": false}
```

## 5. What Actually Works

| Component | Status | Evidence |
|-----------|--------|----------|
| structlog configured | ✅ Yes | logger.py:60-109 |
| File logging enabled | ✅ Yes | logger.py:111-127 |
| Console logging | ✅ Yes | logger.py:74-78 |
| audit_events table | ✅ Exists | Migration 0010 |
| log_audit_event() | ⚠️ Defined | logger.py:144 |
| log_audit_event() called | ❌ Never | 0 callers found |
| INSERT to audit_events | ❌ No | 0 matches |
| /logs endpoint | ❌ Stub | Returns [] |
| /audit endpoint | ❌ Stub | Returns [] |

## 6. Gap Analysis

### Missing Implementation
1. **No log file reader** - /logs can't read engine.log
2. **No audit DB writer** - Events never stored
3. **No audit DB reader** - /audit can't query table
4. **No call sites** - log_audit_event unused

### Documented vs Reality

| Documentation Says | Reality |
|-------------------|---------|
| "Events stored in logs AND audit_events table" | Only logs to file, NOT to DB |
| "Query audit events" | Returns empty array |
| "Query engine logs" | Returns empty array |

## 7. Conclusion

**LOGGING:** Partially working
- File logging: ✅ Active
- Console logging: ✅ Active
- Log queries: ❌ Not implemented

**AUDIT:** NOT IMPLEMENTED
- Table exists: ✅ Yes
- Write function: ⚠️ Defined, never called
- DB writes: ❌ Zero
- DB reads: ❌ Stub endpoint
