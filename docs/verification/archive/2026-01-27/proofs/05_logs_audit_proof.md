# Logs and Audit Endpoints Proof

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. Logs Endpoint Test

### Request
```bash
curl -s -H "X-Local-Token: ***REDACTED***" http://127.0.0.1:8765/api/v1/logs
```

### Response
```json
{"logs":[],"total":0,"has_more":false}
```

### Code Evidence (logs.py:69-100)
```python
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

**VERDICT:** STUB - Returns hardcoded empty response

## 2. Audit Endpoint Test

### Request
```bash
curl -s -H "X-Local-Token: ***REDACTED***" http://127.0.0.1:8765/api/v1/audit
```

### Response
```json
{"events":[],"total":0,"has_more":false}
```

### Code Evidence (logs.py:103-134)
```python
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

**VERDICT:** STUB - Returns hardcoded empty response

## 3. Database Audit Table Check

### Query
```python
cursor.execute('SELECT COUNT(*) FROM audit_events')
```

### Result
```
audit_events row count: 0
```

### Table Exists
```sql
CREATE TABLE audit_events (
  id TEXT PRIMARY KEY,
  ts INTEGER NOT NULL DEFAULT (strftime('%s','now')),
  event_type TEXT NOT NULL,
  actor TEXT,
  profile_id TEXT,
  details_json TEXT,
  FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);
```

**VERDICT:** Table exists but has ZERO rows - no audit events written

## 4. Log File Evidence

### Log File Path
`C:\ProgramData\SuperBrowser\logs\engine.log`

### Last 20 Lines (tokens redacted)
```json
{"current_version": 13, "event": "no_pending_migrations", "level": "info", "ts": 1769464558149, "service": "engine"}
{"event": "database_migrations_complete", "level": "info", "ts": 1769464558150, "service": "engine"}
{"path": "C:\\ProgramData\\SuperBrowser\\data\\superbrowser.sqlite", "event": "database_connected", "level": "info", "ts": 1769464572455, "service": "engine"}
{"current_version": 13, "event": "migration_check_starting", "level": "info", "ts": 1769464572456, "service": "engine"}
{"current_version": 13, "event": "no_pending_migrations", "level": "info", "ts": 1769464572460, "service": "engine"}
{"event": "database_migrations_complete", "level": "info", "ts": 1769464572460, "service": "engine"}
{"path": "C:\\ProgramData\\SuperBrowser\\data\\superbrowser.sqlite", "event": "database_connected", "level": "info", "ts": 1769464579948, "service": "engine"}
{"current_version": 13, "event": "migration_check_starting", "level": "info", "ts": 1769464579949, "service": "engine"}
{"current_version": 13, "event": "no_pending_migrations", "level": "info", "ts": 1769464579953, "service": "engine"}
{"event": "database_migrations_complete", "level": "info", "ts": 1769464579953, "service": "engine"}
{"event": "super_browser_engine_stopping", "level": "info", "ts": 1769464579955, "service": "engine"}
{"path": "/openapi.json", "event": "auth_missing", "level": "warning", "ts": 1769464603310, "service": "engine"}
{"path": "/openapi.json", "event": "auth_missing", "level": "warning", "ts": 1769464611254, "service": "engine"}
{"path": "C:\\ProgramData\\SuperBrowser\\data\\superbrowser.sqlite", "event": "database_connected", "level": "info", "ts": 1769466478945, "service": "engine"}
{"current_version": 13, "event": "migration_check_starting", "level": "info", "ts": 1769466478946, "service": "engine"}
{"current_version": 13, "event": "no_pending_migrations", "level": "info", "ts": 1769466478950, "service": "engine"}
{"event": "database_migrations_complete", "level": "info", "ts": 1769466478951, "service": "engine"}
{"event": "super_browser_engine_stopping", "level": "info", "ts": 1769466478951, "service": "engine"}
{"path": "/docs", "event": "auth_missing", "level": "warning", "ts": 1769466494257, "service": "engine"}
{"path": "/redoc", "event": "auth_missing", "level": "warning", "ts": 1769466495364, "service": "engine"}
```

**VERDICT:** File logging WORKS - structured JSON logs written

## 5. log_audit_event Function

### Definition (logger.py:144-168)
```python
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

### Usage Search
```bash
rg -n "log_audit_event\(" src/
# Result: Only the definition in logger.py:144
```

**VERDICT:** Function defined but NEVER CALLED anywhere in codebase

## Summary

| Component | Status | Evidence |
|-----------|--------|----------|
| /api/v1/logs | STUB | Returns `{"logs":[],"total":0}` |
| /api/v1/audit | STUB | Returns `{"events":[],"total":0}` |
| audit_events table | EXISTS | Schema present, 0 rows |
| log_audit_event() | UNUSED | Defined, never called |
| File logging | WORKS | engine.log has entries |

## Conclusions

1. **Logs endpoint is a STUB** - returns empty, TODO comment in code
2. **Audit endpoint is a STUB** - returns empty, TODO comment in code
3. **audit_events table has 0 rows** - no events written
4. **log_audit_event() is never called** - defined but unused
5. **File logging works** - structlog writes to engine.log
6. **No log reader implemented** - can't query log file via API
