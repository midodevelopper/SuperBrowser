# 10. Implementation Phases (M0-M4)

## Overview

| Milestone | Name | Status | Description |
|-----------|------|--------|-------------|
| M0 | Foundation | ✅ Complete | Health, DB, migrations, logging |
| M1 | Profile CRUD | ✅ Complete | CRUD, start/stop, status |
| M2 | Sessions | ✅ Complete | Export/import, cookies, bookmarks |
| M3 | Anti-Detect | ✅ Complete | JS injection, policies, presets |
| M4 | Native | 🚧 Placeholder | NativeShim, OSHelper executables |

---

## M0 — Foundation

### Deliverables
- [x] FastAPI app skeleton with `/api/v1/health`
- [x] SQLite database with migration system
- [x] Settings table with schema versioning
- [x] Structured logging (JSONL)
- [x] Basic project structure

### Acceptance Criteria
- [x] `GET /api/v1/health` returns `{"status": "healthy"}`
- [x] Migrations apply automatically on startup
- [x] Logs output in JSON format

---

## M1 — Profile CRUD

### Deliverables
- [x] Profile model and repository
- [x] CRUD endpoints (list, create, get, update, delete)
- [x] Profile start/stop with Playwright
- [x] Lock manager for `user_data_dir`
- [x] Run instance tracking

### Acceptance Criteria
- [x] Create profile via API
- [x] Start profile launches browser
- [x] Stop profile closes browser
- [x] Lock prevents concurrent access

---

## M2 — Sessions

### Deliverables
- [x] Storage-state export/import
- [x] Session restore (start with state)
- [x] Cookie management (get, import, export)
- [x] Cookie collector WebSocket
- [x] Bookmarks CRUD
- [x] Extension packs CRUD
- [x] Bulk profile creation (JSON + CSV)

### Acceptance Criteria
- [x] Export storage-state from running profile
- [x] Import storage-state into new profile
- [x] Restore session starts with cookies/localStorage
- [x] Cookie collector streams real-time events
- [x] Bulk CSV creates 10 profiles

---

## M3 — Anti-Detection

### Deliverables
- [x] Anti-detection policy model
- [x] Policy CRUD endpoints
- [x] Presets (QA, Balanced, Aggressive)
- [x] Seed manager (deterministic RNG)
- [x] JS template generator
- [x] Script injection via `add_init_script`
- [x] Configuration validator
- [x] Test endpoint

### Acceptance Criteria
- [x] Create policy with techniques
- [x] Apply preset configuration
- [x] Generate JavaScript injection code
- [x] Inject scripts on profile start
- [x] Validate configuration before apply

### JS Injection Templates
- [x] Canvas fingerprint noise
- [x] WebGL vendor/renderer override
- [x] AudioContext jitter
- [x] Navigator property override
- [x] ClientRects perturbation
- [x] Font enumeration masking
- [x] Media device masking
- [x] WebRTC mode control

---

## M4 — Native Components

### Deliverables
- [ ] NativeShim Rust service
- [ ] OSHelper Go executable
- [ ] PowerShell scripts for OS operations
- [ ] Service registration
- [ ] Engine integration

### NativeShim Features
- [ ] TLS/JA3 fingerprint manipulation
- [ ] Per-profile DNS routing
- [ ] STUN/TURN interception
- [ ] Port pool management (10000-10100)

### OSHelper Features
- [ ] MAC address spoofing
- [ ] Device name spoofing
- [ ] Firewall rule management
- [ ] Rollback tracking

### Current Status
- [x] Python clients implemented (`shim_client.py`, `os_helper_client.py`)
- [x] Rust project structure (`native/network-shim/`)
- [x] Go project structure (`native/os-helper/`)
- [ ] Actual executables not built

---

## Sub-Phase Dependencies

```
M0 ──► M1 ──► M2 ──► M3
                      │
                      ▼
                     M4
```

- M1 requires M0 (database, health)
- M2 requires M1 (profiles, Playwright)
- M3 requires M2 (profile config)
- M4 can proceed in parallel after M1

---

## Verification

Each milestone has verification reports:
- `docs/verification/archive/M0/`
- `docs/verification/archive/M1/`
- `docs/verification/archive/M2/`

Current status: `docs/verification/CURRENT_STATUS.md`
