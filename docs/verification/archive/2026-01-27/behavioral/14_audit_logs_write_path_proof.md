# 14. Audit/Logs Write-Path Proof

## Summary

Audit event logging is **NOT IMPLEMENTED**. The table schema exists but no data is written.

## Evidence

### Search for INSERT Statements

**Command:**
```bash
rg -n 'INSERT INTO audit_events|audit_events.*INSERT' src/
```

**Result:** No matches found

There are **zero** INSERT statements for `audit_events` anywhere in the codebase.

### Database Table Check

**Query:**
```sql
SELECT COUNT(*) FROM audit_events
```

**Result:** `sqlite3.OperationalError: no such table: audit_events`

The `audit_events` table does not exist in the running database.

### Migration File Exists

**File:** `src/db/migrations/0010_create_audit_events.sql`

```sql
-- 0010_create_audit_events.sql
-- UP migration: create audit_events table

-- Migration: 0010_create_audit_events

CREATE TABLE IF NOT EXISTS audit_events (
    id TEXT PRIMARY KEY NOT NULL,
    ts INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    profile_id TEXT,
    payload TEXT,
    FOREIGN KEY (profile_id) REFERENCES profiles(id)
);

CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_events(ts);
CREATE INDEX IF NOT EXISTS idx_audit_profile ON audit_events(profile_id);
```

### Audit Event Schema Exists

**File:** `src/db/models.py:228`
```python
class AuditEvent:
    event_type: str
    # ... other fields
```

### Logging Function Exists (Stub)

**File:** `src/logging/logger.py:145-164`
```python
def audit_event(
    event_type: str,
    ...
):
    """
    These events are stored both in logs and the audit_events database table.
    """
    # Note: actual INSERT is never called
```

### API Endpoints Exist

**File:** `src/api/routes/logs.py:50, 106`
- Has `event_type` field in schemas
- Has query endpoints for audit events
- But no actual data to query

## Analysis

| Component | Status |
|-----------|--------|
| Migration SQL | EXISTS |
| Model class | EXISTS |
| API routes | EXISTS |
| Logger function | EXISTS |
| Actual INSERT calls | **MISSING** |
| Database table | **NOT CREATED** |
| Written data | **NONE** |

## Conclusion

**AUDIT LOGGING IS A STUB**

The architecture is in place:
- Schema designed
- API endpoints defined
- Logger function exists

But implementation is incomplete:
- Migration never ran (table doesn't exist)
- No code actually calls INSERT
- All queries return empty results

This is clearly planned for a future milestone but not yet implemented.
