# Refactor Plan (Project Audit)

Date: 2026-01-30

This plan is based on a full repository scan of all files and folders under `G:\My Drive\Super Browser\super-browser`.

## Goals

- Remove or relocate generated/vendor/artifact files that can be safely removed without impacting runtime.
- Consolidate and de-duplicate documentation.
- Reduce structural drift between parallel backend trees.
- Improve repo cleanliness and searchability.

## Phase 1 — Inventory & Classification

Classify every path into one of:

- `source`: first-party code
- `docs`: user/spec/dev documentation
- `tests`: first-party tests
- `vendor`: third-party packages
- `build`: build outputs
- `cache`: tool caches
- `artifacts`: logs, verification outputs, audit outputs

Current classifications (high confidence):

- vendor: `venv/`, `gui/node_modules/`
- build: `gui/dist/`
- cache: `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`
- artifacts: `out/`, `data/verification/`, `reports/`, `reports_next/`, `reports_next2/`, `.playwright-mcp/`, `profile*_results.json`, `=24.1.0`, `super_browser.db`
- source: `src/`, `server/`, `native/`, `gui/src/`, `scripts/`, `tools/`
- docs: `docs/`
- tests: `tests/`, `gui/tests/`, `server/tests/`

## Phase 2 — Safe Removal / Relocation

### Always safe to remove (regenerable or cache)

- `venv/`
- `gui/node_modules/`
- `gui/dist/`
- `__pycache__/` (all)
- `.pytest_cache/`
- `.ruff_cache/`
- `.playwright-mcp/`
- `out/`
- `data/verification/`
- `reports/`
- `reports_next/`
- `reports_next2/`
- `profile1_results.json`, `profile5_results.json`
- `super_browser.db` (0 bytes)
- `=24.1.0`

### Move to archive (if you want to keep history)

- `docs/verification/audit/2026-01-26/**` -> `docs/verification/archive/2026-01-26/`
- OpenAPI snapshots under `reports*` and `data/verification/**/openapi_*` -> `docs/verification/archive/<date>/openapi/`

## Phase 3 — Documentation Consolidation

### Canonical doc structure

- `docs/user/` — quickstart, installation, CLI, user features
- `docs/spec/` — architecture, DB schema, API spec
- `docs/developer/` — build/setup/contributing
- `docs/verification/` — latest audit only
- `docs/verification/archive/<date>/` — historical audits

### Merge / remove duplicates

- Merge `docs/Quick Start Advanced features.md` into `docs/user/quickstart.md`
- Split `docs/Advanced Anti-Detection Features.md` and `docs/PROFILE_SETTINGS_DOCUMENTATION.md` into:
  - `docs/user/advanced-features.md`
  - `docs/spec/anti-detect.md`
- Keep `docs/api/openapi.yaml` as the canonical spec. Move/remove generated OpenAPI snapshots.

### Cleanup empties

- Remove empty `docs/anti-detect/` (or populate and link)
- Remove empty `docs/verification/archive/` if unused, or use it as the archive target

## Phase 4 — Backend Structure Simplification

There are parallel backend trees (`src/` and `server/`). Choose one canonical root:

- Option A: keep `src/` as canonical and move `server/` to `archive/server_legacy/`
- Option B: keep `server/` as canonical and migrate `src/api`, `src/db` into it

Then:

- Align import paths
- Consolidate tests (`tests/` vs `server/tests/`)
- Update docs to point to canonical backend tree

## Phase 5 — Guardrails

Add/expand `.gitignore` entries for:

- `venv/`
- `gui/node_modules/`
- `gui/dist/`
- `out/`
- `data/verification/`
- `reports*/`
- `.pytest_cache/`, `.ruff_cache/`, `__pycache__/`
- `.playwright-mcp/`
- `profile*_results.json`
- `super_browser.db`

## Phase 6 — Developer Experience

Add helper scripts:

- `scripts/clean_artifacts.ps1` — remove caches/build/artifacts
- `scripts/rebuild_gui.ps1` — clean + reinstall + rebuild

Add a `docs/README.md` index that links to canonical docs.

## Deliverables

- Cleaned repo with artifact removal
- Consolidated documentation structure
- Single canonical backend tree
- Updated docs and ignore rules

## File-by-file Action List

Notation:
- delete = safe to remove without affecting runtime
- move = relocate to new path (archive or canonical docs)
- merge into = content should be merged into target, then source deleted
- keep = canonical or required

### Root-level files

- delete `profile1_results.json`
- delete `profile5_results.json`
- delete `super_browser.db` (0 bytes)
- delete `=24.1.0` (pip output artifact)
- keep `README.md`
- keep `pyproject.toml`
- keep `requirements.txt`
- keep `CHANGELOG.md`
- keep `IMPLEMENTATION_PLAN.md`
- keep `M0_VERIFICATION_REPORT.md`
- keep `M1_VERIFICATION_REPORT.md`
- keep `M2_VERIFICATION_REPORT.md`
- keep `M0_M1_M2_VERIFICATION_REPORT.md`
- keep `package-lock.json` (root lockfile, if used by tooling)

### Vendor / Build / Cache / Artifacts

- delete `venv/` (local Python environment)
- delete `gui/node_modules/` (npm install output)
- delete `gui/dist/` (frontend build output)
- delete `.playwright-mcp/` (screenshots)
- delete `.pytest_cache/`
- delete `.ruff_cache/`
- delete all `__pycache__/` under `src/`, `server/`, `tests/`, `gui/`
- delete `out/` (generated logs and audit outputs)
- delete `data/verification/` (generated verification runs)
- delete `reports/`, `reports_next/`, `reports_next2/` (generated reports)

### Documentation (canonical structure and merges)

- merge into `docs/user/quickstart.md`:
  - `docs/Quick Start Advanced features.md` (then delete)
- merge into `docs/user/advanced-features.md` (new file to create):
  - `docs/Advanced Anti-Detection Features.md` (then delete)
- merge into `docs/spec/anti-detect.md` (new file to create):
  - `docs/PROFILE_SETTINGS_DOCUMENTATION.md` (then delete)
- planned new files and merge mapping:
  - `docs/user/advanced-features.md` (new)
    - sources:
      - `docs/Advanced Anti-Detection Features.md` (user-facing sections)
      - `docs/PROFILE_SETTINGS_DOCUMENTATION.md` (user-facing sections)
    - remove duplicates after merge
  - `docs/spec/anti-detect.md` (new)
    - sources:
      - `docs/Advanced Anti-Detection Features.md` (technical details, implementation notes)
      - `docs/PROFILE_SETTINGS_DOCUMENTATION.md` (schema/fields/constraints)
    - remove duplicates after merge
  - `docs/user/quickstart.md` (existing)
    - sources:
      - `docs/Quick Start Advanced features.md`
    - remove duplicates after merge

#### Planned section outlines (plan only)

`docs/user/advanced-features.md` (new)
- Title: Advanced Features
- 1. Overview (source: Advanced Anti-Detection Features.md)
- 2. Feature Matrix / Capabilities (source: Advanced Anti-Detection Features.md)
- 3. Profile Settings (user-facing summary) (source: PROFILE_SETTINGS_DOCUMENTATION.md)
- 4. Anti-detection Toggles (source: Advanced Anti-Detection Features.md)
- 5. Presets and Templates (source: Advanced Anti-Detection Features.md)
- 6. Known Limitations / Caveats (source: Advanced Anti-Detection Features.md)
- 7. Troubleshooting (source: PROFILE_SETTINGS_DOCUMENTATION.md + Advanced Anti-Detection Features.md)
- 8. Related Docs (links to `docs/user/quickstart.md`, `docs/spec/anti-detect.md`)

`docs/spec/anti-detect.md` (new)
- Title: Anti-Detection System (Spec)
- 1. Scope and Goals (source: Advanced Anti-Detection Features.md)
- 2. Architecture Overview (source: Advanced Anti-Detection Features.md + spec docs if referenced)
- 3. Configuration Schema (source: PROFILE_SETTINGS_DOCUMENTATION.md)
- 4. Validation Rules / Constraints (source: PROFILE_SETTINGS_DOCUMENTATION.md)
- 5. Injection / Script Generation Pipeline (source: Advanced Anti-Detection Features.md)
- 6. Preset Definitions (source: Advanced Anti-Detection Features.md)
- 7. Observability / Logging Touchpoints (source: OBSERVABILITY_SYSTEM.md if referenced)
- 8. Security Considerations (source: spec/14-security-compliance.md if referenced)
- 9. Open Questions / Deferred Items (source: spec/15-open-questions.md if referenced)

`docs/user/quickstart.md` (existing, expanded)
- Add section: Advanced Features (source: Quick Start Advanced features.md)
- Add section: Anti-Detection Quick Tips (source: Advanced Anti-Detection Features.md)

#### Mapping table (section → source file → destination heading)

`docs/user/advanced-features.md`
- Overview → `docs/Advanced Anti-Detection Features.md` → `# Advanced Features / Overview`
- Feature Matrix / Capabilities → `docs/Advanced Anti-Detection Features.md` → `## Feature Matrix`
- Profile Settings (summary) → `docs/PROFILE_SETTINGS_DOCUMENTATION.md` → `## Profile Settings (Summary)`
- Anti-detection Toggles → `docs/Advanced Anti-Detection Features.md` → `## Anti-detection Toggles`
- Presets and Templates → `docs/Advanced Anti-Detection Features.md` → `## Presets and Templates`
- Known Limitations / Caveats → `docs/Advanced Anti-Detection Features.md` → `## Limitations`
- Troubleshooting → `docs/PROFILE_SETTINGS_DOCUMENTATION.md` + `docs/Advanced Anti-Detection Features.md` → `## Troubleshooting`
- Related Docs → (new) → `## Related Docs`

`docs/spec/anti-detect.md`
- Scope and Goals → `docs/Advanced Anti-Detection Features.md` → `# Anti-Detection System / Scope`
- Architecture Overview → `docs/Advanced Anti-Detection Features.md` → `## Architecture`
- Configuration Schema → `docs/PROFILE_SETTINGS_DOCUMENTATION.md` → `## Configuration Schema`
- Validation Rules / Constraints → `docs/PROFILE_SETTINGS_DOCUMENTATION.md` → `## Validation Rules`
- Injection / Script Generation Pipeline → `docs/Advanced Anti-Detection Features.md` → `## Injection Pipeline`
- Preset Definitions → `docs/Advanced Anti-Detection Features.md` → `## Preset Definitions`
- Observability / Logging Touchpoints → `docs/OBSERVABILITY_SYSTEM.md` → `## Observability Touchpoints`
- Security Considerations → `docs/spec/14-security-compliance.md` → `## Security Considerations`
- Open Questions / Deferred Items → `docs/spec/15-open-questions.md` → `## Open Questions`

`docs/user/quickstart.md`
- Advanced Features → `docs/Quick Start Advanced features.md` → `## Advanced Features`
- Anti-Detection Quick Tips → `docs/Advanced Anti-Detection Features.md` → `## Anti-Detection Quick Tips`

#### Delete-after-merge checklist (exact paths)

- `docs/Quick Start Advanced features.md`
- `docs/Advanced Anti-Detection Features.md`
- `docs/PROFILE_SETTINGS_DOCUMENTATION.md`
- keep `docs/user/installation.md`
- keep `docs/user/cli-reference.md`
- keep `docs/spec/*` (all existing spec docs)
- keep `docs/adr/*` (architecture decision records)
- keep `docs/api/openapi.yaml` as canonical OpenAPI
- move `docs/verification/audit/2026-01-26/**` -> `docs/verification/archive/2026-01-26/`
- keep `docs/verification/CURRENT_STATUS.md`
- keep `docs/_consistency/*` for traceability (optionally move under `docs/archive/consistency/` if you want to trim)

### OpenAPI snapshot artifacts (move or delete)

- move `reports/openapi_live.json` -> `docs/verification/archive/<date>/openapi/openapi_live.json`
- move `reports_next/02_openapi_live.json` -> `docs/verification/archive/<date>/openapi/openapi_live.json`
- delete `data/verification/**/openapi_served*.json|yaml|txt`
- delete `data/verification/**/openapi_diff.txt`

### Tests

- keep `tests/` (canonical)
- move `server/tests/` -> `tests/server_legacy/` if `server/` is archived
- keep `gui/tests/`

### Backend structure (choose one option)

Option A (recommended if `src/` is canonical):
- keep `src/`
- move `server/` -> `archive/server_legacy/`
- update docs and scripts to reference `src/` only

Option B (if `server/` is canonical):
- keep `server/`
- migrate `src/api`, `src/db`, `src/services` into `server/`
- remove `src/api` and `src/db` after migration
- update docs and scripts to reference `server/` only


