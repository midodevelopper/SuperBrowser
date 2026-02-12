# Documentation Index

**Generated:** 2026-01-26
**Purpose:** Index all documentation and evidence files in the repository

---

## 1. Core Documentation

| File | Purpose |
|------|---------|
| `README.md` | Project overview, quick start, structure |
| `CHANGELOG.md` | Version history and changes |
| `requirements.txt` | Python dependencies |
| `pyproject.toml` | Project metadata and tool config |

---

## 2. Specification Documents (`docs/spec/`)

| File | Purpose |
|------|---------|
| `index.md` | Table of contents for all spec docs |
| `01-executive-summary.md` | High-level project overview |
| `02-locked-decisions.md` | **IMMUTABLE** decisions (Python 3.11, paths, limits) |
| `03-scope-mvp-deferred.md` | What's in MVP vs deferred |
| `04-architecture.md` | System architecture |
| `05-project-structure.md` | Directory layout |
| `06-database-schema.md` | SQLite tables and migrations |
| `07-api-specification.md` | REST API design |
| `08-locking-concurrency.md` | Lock mechanism and concurrency limits |
| `09-observability-logging.md` | Logging and audit events |
| `10-implementation-phases.md` | Milestone definitions |
| `11-testing-strategy.md` | Test approach |
| `12-ci-cd-plan.md` | GitHub Actions configuration |
| `13-packaging-installer.md` | PyInstaller and Inno Setup |
| `14-security-compliance.md` | Security considerations |
| `15-open-questions.md` | Unresolved items |
| `16-pending-artifacts.md` | Incomplete deliverables |
| `17-developer-checklist.md` | Dev onboarding checklist |
| `18-appendices.md` | Reference tables |

---

## 3. Architecture Decision Records (`docs/adr/`)

| File | Purpose |
|------|---------|
| `index.md` | ADR index |
| `0001-python-fastapi-playwright.md` | Core tech stack decision |
| `0002-persistent-profile-locking.md` | Lock mechanism design |
| `0003-packaging-pyinstaller-inno.md` | Packaging approach |
| `0004-ci-github-actions.md` | CI/CD platform choice |
| `0005-nativeshim-service.md` | Native TLS service design |
| `0006-engine-service.md` | Windows service architecture |

---

## 4. API Documentation (`docs/api/`)

| File | Purpose |
|------|---------|
| `openapi.yaml` | **OUTDATED** - Static OpenAPI spec (21 paths vs 54 live) |

---

## 5. User Documentation (`docs/user/`)

| File | Purpose |
|------|---------|
| `installation.md` | Installation guide |
| `quickstart.md` | Getting started tutorial |
| `cli-reference.md` | CLI/API usage reference |

---

## 6. Developer Documentation (`docs/developer/`)

| File | Purpose |
|------|---------|
| `contributing.md` | Contribution guidelines |

---

## 7. Verification & Audit Reports

### Current Status (`docs/verification/`)

| File | Purpose |
|------|---------|
| `CURRENT_STATUS.md` | **CANONICAL** - Current implementation status |
| `audit/2026-01-26/index.md` | Latest audit index |
| `audit/2026-01-26/00_repo_fingerprint.md` | Repository state snapshot |
| `audit/2026-01-26/01_architecture_map.md` | Architecture analysis |
| `audit/2026-01-26/02_api_openapi_status.md` | API documentation status |
| `audit/2026-01-26/03_db_migrations_status.md` | Database migration status |
| `audit/2026-01-26/04_features_implemented_vs_docs.md` | Feature completeness |
| `audit/2026-01-26/05_packaging_ci_status.md` | Build/deploy status |
| `audit/2026-01-26/06_gui_readiness_tauri.md` | GUI framework status |
| `audit/2026-01-26/07_risks_and_unknowns.md` | Risk assessment |

### Evidence Reports (`reports/`)

| File | Purpose |
|------|---------|
| `FULL_AUDIT_REPORT.md` | Consolidated audit report |
| `00_repo_fingerprint.md` | Repository snapshot |
| `01_architecture_map.md` | Architecture findings |
| `02_api_openapi_status.md` | OpenAPI analysis |
| `03_db_migrations_status.md` | Migration verification |
| `04_features_implemented_vs_docs.md` | Feature gap analysis |
| `05_packaging_ci_status.md` | Packaging status |
| `06_gui_readiness_electron.md` | GUI status |
| `07_risks_and_unknowns.md` | Risk register |
| `08_runtime_smoke_test.md` | Runtime verification |
| `09_concurrency_enforcement.md` | **KEY** - Concurrency NOT enforced |
| `10_logging_audit_reality.md` | **KEY** - Audit is stub |
| `11_native_shim_oshelper_reality.md` | Native service status |
| `12_cloud_sync_readiness.md` | Cloud sync NOT implemented |
| `13_dependency_health.md` | Dependency analysis |
| `openapi_live.json` | Live OpenAPI snapshot |

### Runtime Evidence (`reports_next/`)

| File | Purpose |
|------|---------|
| `01_runtime_start_proof.md` | Server startup proof |
| `02_openapi_live.json` | Live OpenAPI (54 paths) |
| `03_db_migrations_proof.md` | Migration execution proof |
| `04_ws_cookie_collector_proof.md` | WebSocket verification |
| `05_logs_audit_proof.md` | Logging verification |
| `06_concurrency_smoke_proof.md` | Concurrency test |
| `07_packaging_installer_proof.md` | Packaging status |
| `08_native_build_probe.md` | Native build status |
| `09_env_and_config_matrix.md` | Environment matrix |

### Behavioral Proof (`reports_next2/`)

| File | Purpose |
|------|---------|
| `CONSOLIDATED_BEHAVIORAL_PROOF_AUDIT.md` | **KEY** - All E2E proofs |
| `10_sessions_e2e_proof.md` | Session export working |
| `11_cookies_and_ws_e2e_proof.md` | Cookies working |
| `12_bookmarks_e2e_proof.md` | Bookmarks CRUD working |
| `13_extension_packs_e2e_proof.md` | Extension packs working |
| `14_audit_logs_write_path_proof.md` | **KEY** - Audit NOT implemented |
| `15_native_api_surface_proof.md` | Native APIs are stubs |
| `16_concurrency_path_proof.md` | **KEY** - Lock manager only |

---

## 8. Legacy/Archived (`data/verification/`)

| Folder | Purpose |
|--------|---------|
| `M0_EVIDENCE_REPORT.md` | M0 verification |
| `inspection_20260125_153420/` | Inspection outputs |
| `m0_m3_20260125_092651/` | OpenAPI comparison data |
| `openapi_update_20260125_094041/` | OpenAPI update attempt |
| `full_run_20260125_095653/` | Full verification run |

---

## 9. Native Component Docs

| File | Purpose |
|------|---------|
| `native/network-shim/README.md` | NativeShim Rust project |
| `native/os-helper/README.md` | OSHelper Go project |

---

## 10. Packaging Docs

| File | Purpose |
|------|---------|
| `packaging/README.md` | Packaging instructions |
