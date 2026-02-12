# Documentation Patch Summary

**Generated:** 2026-01-26
**Purpose:** Track all documentation changes made during consistency audit

---

## Files Modified

### 1. `docs/spec/02-locked-decisions.md`

**Change:** Added Python version development note

**Before:**
```markdown
| Python Version | **3.11** | ✓ Locked |
```

**After:**
```markdown
| Python Version | **3.11** | ✓ Locked |

> **Dev Note:** Development may use newer Python versions (e.g., 3.14.x) for testing; production target remains 3.11.
```

**Justification:** Verified runtime is Python 3.14.2 while docs specify 3.11. Note clarifies the distinction between target and current dev environment.

---

### 2. `docs/spec/03-scope-mvp-deferred.md`

**Change:** Added Owner Decision for Cloud Sync

**Before:**
```markdown
| Telemetry/cloud sync | Deferred | NOT part of MVP |
```

**After:**
```markdown
| Telemetry/cloud sync | Deferred | NOT part of MVP |

> **Owner Decision (2026-01-26):** When Cloud Sync is implemented:
> - **Source of Truth:** Server-authoritative (السيرفر هو المرجع الرسمي)
> - **MVP Artifacts:** Artifacts 1-6 will sync from day one
```

**Justification:** Owner explicitly specified sync design decisions. Documenting now prevents future ambiguity.

---

### 3. `docs/spec/09-observability-logging.md`

**Changes:** Added two implementation notes

**Change A - Audit DB Write Path:**
```markdown
> **Implementation Note (2026-01-26):** The audit DB write path is not yet wired. Events currently log to file only. The `log_audit_event()` function exists but is not called. See `reports_next2/14_audit_logs_write_path_proof.md` for evidence.
```

**Change B - API Endpoint Stubs:**
```markdown
> **API Endpoint Note (2026-01-26):** The `/api/v1/logs` and `/api/v1/audit` endpoints exist but are currently stubs that return empty arrays. Log file reading and audit DB querying are not yet implemented.
```

**Justification:** Evidence reports prove no INSERT calls exist and endpoints return empty arrays. Docs implied full functionality.

---

### 4. `docs/api/openapi.yaml`

**Change:** Added outdated notice to description

**Added text:**
```yaml
**NOTICE (2026-01-26):** This static OpenAPI spec is OUTDATED. It contains 21 paths
while the live server has 54 endpoints. For accurate API documentation, fetch from
the running server at /openapi.json or /api/v1/docs.
```

**Justification:** Static file has 21 paths; live server has 54. Users need to know which is authoritative.

---

### 5. `README.md`

**Change:** Updated concurrency limit descriptions

**Before:**
```markdown
| Max concurrent profiles | 10 | Soft limit |
| Hard max | 15 | Hard limit |
```

**After:**
```markdown
| Max concurrent profiles | 10 | Configured (enforcement pending) |
| Hard max | 15 | Configured (enforcement pending) |
```

**Justification:** Evidence proves limits exist as constants but enforcement code is not implemented.

---

### 6. `requirements.txt`

**Change:** Updated Python version comment

**Before:**
```
# Python 3.11 required
```

**After:**
```
# Python 3.11+ required (target: 3.11, tested up to 3.14)
```

**Justification:** Current dev runtime is 3.14.2; production target is 3.11. Comment now reflects both.

---

## Summary Statistics

| Metric | Count |
|--------|-------|
| Files modified | 6 |
| Lines added | ~25 |
| Lines changed | 4 |
| Lines removed | 0 |

## Verification

All changes are:
- ✅ Non-breaking (additive notes only)
- ✅ Backed by evidence (reports_next2/* proofs)
- ✅ Aligned with Owner Decisions
- ✅ Dated for traceability
