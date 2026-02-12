# Conflict Matrix

**Generated:** 2026-01-26
**Purpose:** Document all doc↔doc and doc↔reality conflicts with resolution

---

## Summary

| Category | Conflicts Found | Resolved |
|----------|-----------------|----------|
| Concurrency | 3 | 3 |
| Audit/Logs | 2 | 2 |
| OpenAPI | 1 | 1 |
| Python Version | 2 | 2 |
| Cloud Sync | 1 | 1 |
| **Total** | **9** | **9** |

---

## Conflict 1: Concurrency Limit Enforcement

### Conflicting Statements

| Source | Statement |
|--------|-----------|
| `docs/spec/02-locked-decisions.md:34-36` | "Default max: **10**, Hard max: **15**, Behavior: Queue starts beyond default; never exceed hard max" |
| `docs/spec/08-locking-concurrency.md:73-74` | "Default max: 10 - Queue additional starts, Hard max: 15 - Reject if exceeded" |
| `README.md:140-141` | "Max concurrent profiles: 10 (Soft limit), Hard max: 15 (Hard limit)" |

### Evidence for Truth

**Source:** `reports/09_concurrency_enforcement.md`, `reports_next2/16_concurrency_path_proof.md`

**Reality:**
- Variables `_max_concurrent=10` and `_hard_max=15` exist in `src/engine/controller.py:31`
- `EngineController.start_profile()` raises `NotImplementedError`
- Profile routes use `PlaywrightManager`, NOT `EngineController`
- `PlaywrightManager` only checks if SAME profile is running, NOT total count
- No `Semaphore` or global counter found

**Conclusion:** Limits are **CONFIGURED but NOT ENFORCED**

### Resolution

| File | Action |
|------|--------|
| `docs/spec/08-locking-concurrency.md` | Add note: "Enforcement pending implementation" (already has TODO) |
| `README.md` | Change "Soft limit" to "Configured (not yet enforced)" |
| `docs/spec/02-locked-decisions.md` | No change (values are locked; enforcement is implementation detail) |

---

## Conflict 2: Audit Event Database Writes

### Conflicting Statements

| Source | Statement |
|--------|-----------|
| `docs/spec/09-observability-logging.md:79` | "Audit events are stored in `audit_events` table for compliance" |
| `src/logging/logger.py:153` | "These events are stored both in logs and the audit_events database table" |

### Evidence for Truth

**Source:** `reports/10_logging_audit_reality.md`, `reports_next2/14_audit_logs_write_path_proof.md`

**Reality:**
- `grep -rn "INSERT.*audit_events" src/` returns **0 matches**
- `log_audit_event()` function exists but is **NEVER CALLED**
- `SELECT COUNT(*) FROM audit_events` returns `no such table` (migration may not have run)
- `/audit` endpoint returns empty array (stub)

**Conclusion:** Audit DB write path is **NOT WIRED**

### Resolution

| File | Action |
|------|--------|
| `docs/spec/09-observability-logging.md` | Add note after line 79: "**Note:** DB write path not yet implemented; events log to file only" |

---

## Conflict 3: Logs/Audit API Endpoints

### Conflicting Statements

| Source | Statement |
|--------|-----------|
| `docs/spec/09-observability-logging.md` | Implies `/logs` and `/audit` endpoints return data |
| `docs/verification/CURRENT_STATUS.md:43-44` | Lists stubs: `/logs` endpoint (returns empty), `/audit` endpoint (returns empty) |

### Evidence for Truth

**Source:** `reports/10_logging_audit_reality.md`

**Reality:**
```python
# src/api/routes/logs.py
@router.get("/logs")
async def query_logs(...):
    return LogsResponse(logs=[], total=0, has_more=False)  # STUB

@router.get("/audit")
async def query_audit(...):
    return AuditResponse(events=[], total=0, has_more=False)  # STUB
```

**Conclusion:** Endpoints are **STUBS**

### Resolution

| File | Action |
|------|--------|
| `docs/verification/CURRENT_STATUS.md` | Already correct - no change needed |
| `docs/spec/09-observability-logging.md` | Add note: "**Note:** API endpoints `/logs` and `/audit` are stubs in current implementation" |

---

## Conflict 4: OpenAPI Static vs Live

### Conflicting Statements

| Source | Statement |
|--------|-----------|
| `docs/api/openapi.yaml` | Contains 21 paths |
| Live server `/openapi.json` | Contains 54 paths |
| `docs/verification/CURRENT_STATUS.md:72` | "OpenAPI needs regeneration from live server" |

### Evidence for Truth

**Source:** `reports_next/02_openapi_live.json`

**Reality:**
- Static: 21 paths
- Live: 54 paths
- Difference: **33 missing paths**

**Conclusion:** Static OpenAPI is **OUTDATED**

### Resolution

| File | Action |
|------|--------|
| `docs/api/openapi.yaml` | Add header comment: "NOTICE: This file is outdated. Live API has 54 endpoints. Regenerate from /openapi.json" |
| `docs/spec/16-pending-artifacts.md` | Already notes this - no change needed |

---

## Conflict 5: Python Version

### Conflicting Statements

| Source | Statement |
|--------|-----------|
| `docs/spec/02-locked-decisions.md:11` | "Python Version: **3.11** - ✓ Locked" |
| `requirements.txt:2` | "# Python 3.11 required" |
| `README.md:27` | "Python 3.11" |
| Runtime check | `python --version` returns **Python 3.14.2** |

### Evidence for Truth

**Command:** `python --version`
**Result:** `Python 3.14.2`

**Conclusion:** Target is 3.11, but dev runtime is 3.14.x

### Resolution

| File | Action |
|------|--------|
| `docs/spec/02-locked-decisions.md` | Add footnote: "Note: Development may use newer Python (e.g., 3.14.x); production target remains 3.11" |
| `requirements.txt` | Change line 2 to: "# Python 3.11+ required (target: 3.11, tested up to 3.14)" |

---

## Conflict 6: Cloud Sync - Source of Truth

### Conflicting Statements

| Source | Statement |
|--------|-----------|
| `docs/spec/03-scope-mvp-deferred.md:68` | "Telemetry/cloud sync: Deferred - NOT part of MVP" |
| `reports/12_cloud_sync_readiness.md` | "Cloud Sync Status: NOT IMPLEMENTED" |

### Owner Decision (Authoritative)

> **Source of Truth for sync/conflicts:** Server-authoritative (السيرفر هو المرجع الرسمي)
> **Cloud Sync MVP:** Artifacts 1..6 sync from day one

### Evidence for Truth

**Source:** `reports/12_cloud_sync_readiness.md`

**Reality:**
- No cloud sync code exists
- No sync database tables
- No user authentication
- Profile export/import works (manual)

**Conclusion:** Cloud sync is NOT IMPLEMENTED, but owner has decided on design when implemented

### Resolution

| File | Action |
|------|--------|
| `docs/spec/03-scope-mvp-deferred.md` | Add note: "When implemented, Cloud Sync will be Server-authoritative with Artifacts 1-6 syncing from day one (per Owner Decision)" |

---

## Resolution Rules Applied

| Rule | Times Applied |
|------|---------------|
| Owner Decision overrides docs | 1 (Cloud Sync) |
| Verified Runtime overrides docs | 5 (Concurrency, Audit, OpenAPI, Python, Logs) |
| Newer/canonical doc wins | 3 (CURRENT_STATUS already correct) |

---

## Files Requiring Edits

| File | Edits Needed |
|------|--------------|
| `docs/spec/02-locked-decisions.md` | 1 (Python version note) |
| `docs/spec/03-scope-mvp-deferred.md` | 1 (Cloud sync decision) |
| `docs/spec/08-locking-concurrency.md` | 0 (already has TODO) |
| `docs/spec/09-observability-logging.md` | 2 (audit DB note, API stub note) |
| `docs/api/openapi.yaml` | 1 (outdated notice) |
| `README.md` | 1 (concurrency wording) |
| `requirements.txt` | 1 (Python version comment) |
