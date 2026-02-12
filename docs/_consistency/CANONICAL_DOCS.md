# Canonical Documentation Classification

**Generated:** 2026-01-26
**Purpose:** Establish document authority hierarchy for conflict resolution

---

## Tier-1: Canonical (Most Authoritative)

These documents are the **source of truth** for their respective domains.

| Document | Domain | Why Canonical |
|----------|--------|---------------|
| `docs/spec/02-locked-decisions.md` | Decisions | Explicitly marked IMMUTABLE |
| `docs/verification/CURRENT_STATUS.md` | Status | Referenced by README, actively maintained |
| `README.md` | Overview | Project entry point |
| `reports_next2/CONSOLIDATED_BEHAVIORAL_PROOF_AUDIT.md` | Runtime Reality | Latest verified E2E evidence |

### Conflict Resolution Rule
When Tier-1 docs conflict with each other:
1. **Owner Decisions** (provided in task) override all
2. **Verified Runtime Evidence** overrides written docs
3. **02-locked-decisions.md** for immutable items

---

## Tier-2: Supporting (Detailed Specifications)

These documents elaborate on Tier-1 decisions.

| Document | Domain |
|----------|--------|
| `docs/spec/08-locking-concurrency.md` | Locking/Concurrency details |
| `docs/spec/09-observability-logging.md` | Logging/Audit details |
| `docs/spec/07-api-specification.md` | API design |
| `docs/spec/03-scope-mvp-deferred.md` | Scope definition |
| `docs/adr/0001-python-fastapi-playwright.md` | Tech stack rationale |
| `docs/adr/0002-persistent-profile-locking.md` | Lock design rationale |

### Conflict Resolution Rule
When Tier-2 conflicts with Tier-1:
- Tier-1 wins; update Tier-2 to align

---

## Tier-3: Historical/Evidence (Reference Only)

These documents capture point-in-time state or legacy info.

| Document | Domain |
|----------|--------|
| `reports/09_concurrency_enforcement.md` | Concurrency audit evidence |
| `reports/10_logging_audit_reality.md` | Audit system evidence |
| `reports/12_cloud_sync_readiness.md` | Cloud sync evidence |
| `M0_VERIFICATION_REPORT.md` | Milestone 0 completion |
| `M1_VERIFICATION_REPORT.md` | Milestone 1 completion |
| `M2_VERIFICATION_REPORT.md` | Milestone 2 completion |
| `M0_M1_M2_VERIFICATION_REPORT.md` | Combined milestone report |

### Conflict Resolution Rule
When Tier-3 conflicts with current reality:
- Re-verify and update the Tier-3 doc OR mark as historical

---

## Documents That Need Updates

Based on this audit, the following need alignment:

| Document | Issue | Required Action |
|----------|-------|-----------------|
| `docs/spec/08-locking-concurrency.md` | Claims limits enforced | Add "Note: not yet enforced" |
| `docs/spec/09-observability-logging.md` | Claims audit DB writes | Add "Note: write path not wired" |
| `README.md` | Claims 10/15 hard limit enforced | Clarify as "configured, not enforced" |
| `docs/spec/02-locked-decisions.md` | Python 3.11 only | Add note about 3.14 dev runtime |
| `docs/api/openapi.yaml` | 21 paths vs 54 live | Mark as outdated, reference live |
| `docs/verification/CURRENT_STATUS.md` | Already notes issues | Verify alignment |

---

## Owner Decision Integration

Per task instructions, these Owner Decisions are **authoritative**:

1. **Cloud Sync Source of Truth:** Server-authoritative (السيرفر هو المرجع الرسمي)
2. **Cloud Sync MVP Artifacts:** Artifacts 1-6 sync from day one

These must be reflected wherever sync/conflict topics appear in docs.

---

## Authority Chain

```
Owner Decisions (task input)
    ↓
Verified Runtime Evidence (reports_next2/*)
    ↓
Tier-1 Canonical Docs
    ↓
Tier-2 Supporting Docs
    ↓
Tier-3 Historical Docs
```
