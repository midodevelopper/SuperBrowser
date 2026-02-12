# Changelog

All notable changes to Super Browser will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.0] - 2026-02-12

### Added
- Documentation restructure with focused spec files
- ADR (Architecture Decision Records) documentation
- User documentation (installation, quickstart, CLI reference, advanced features)
- Developer contributing guide
- Verification audit archive structure
- Anti-detection technical specification (`docs/spec/anti-detect.md`)
- Documentation index (`docs/README.md`)
- Developer helper scripts (`scripts/clean_artifacts.ps1`, `scripts/setup_dev.ps1`)
- `.gitignore` for version control
- Git repository initialization

### Changed
- Split master documentation into 18 focused spec files
- Reorganized documentation into `docs/spec/`, `docs/adr/`, `docs/user/`, `docs/developer/`
- Consolidated 3 report directories into `docs/verification/archive/`
- Consolidated verification scripts into `scripts/`
- Removed legacy `install/` directory (superseded by `packaging/`)
- Aligned all version numbers to 1.1.0
- Archived root-level verification reports to `docs/verification/archive/v1.1/`

### Removed
- Stale root files (`=24.1.0`, `nul`, `super_browser.db`, profiling data)
- Duplicate installer configuration (`install/super-browser.iss`)
- Legacy verification script (`scripts/verify_m0.ps1`)
- Regenerable caches (venv, node_modules, __pycache__, etc.)

## [0.1.0] - 2026-01-25

### Added

#### M0 - Foundation
- FastAPI application skeleton
- Health check endpoints (`/health`, `/health/detailed`)
- SQLite database with migration system
- Settings table with schema versioning
- Structured logging (JSONL format)

#### M1 - Profile CRUD
- Profile model and repository
- CRUD endpoints (list, create, get, update, delete)
- Profile start/stop with Playwright persistent context
- Lock manager for `user_data_dir` exclusive access
- Run instance tracking

#### M2 - Sessions
- Storage-state export/import
- Session restore (start with saved state)
- Cookie management (get, import, export)
- Cookie collector WebSocket for real-time streaming
- Bookmarks CRUD
- Extension packs CRUD
- Bulk profile creation (JSON and CSV)

#### M3 - Anti-Detection
- Anti-detection policy model and CRUD
- Presets (QA, Balanced, Aggressive)
- Seed manager for deterministic fingerprints
- JavaScript template generator
- Script injection via `add_init_script`
- Configuration validator
- Test endpoint for verification

#### Packaging
- PyInstaller specification (`packaging/superbrowser.spec`)
- Inno Setup installer script (`packaging/installer.iss`)

#### CI/CD
- GitHub Actions workflow for linting and testing
- E2E privileged workflow placeholder

### Not Implemented (M4 - Placeholder)
- NativeShim Rust service (project structure only)
- OSHelper Go executable (project structure only)
- Python clients for both are implemented

---

## Version History

| Version | Date | Milestone |
|---------|------|-----------|
| 1.1.0 | 2026-02-12 | Repository cleanup, docs consolidation, version alignment |
| 0.1.0 | 2026-01-25 | M0-M3 Complete |
