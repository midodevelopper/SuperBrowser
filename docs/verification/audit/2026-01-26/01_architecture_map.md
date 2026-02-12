# Architecture Map Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Read-Only Audit

## 1. High-Level Directory Structure

```
super-browser/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── e2e-privileged.yml
├── docs/
│   └── api/
│       └── openapi.yaml
├── install/                    (empty/placeholder)
├── native/
│   ├── network-shim/           (M4 placeholder - Rust)
│   │   ├── Cargo.toml
│   │   ├── README.md
│   │   └── src/
│   └── os-helper/              (M4 placeholder - Go)
│       ├── go.mod
│       ├── README.md
│       ├── scripts/
│       └── src/
├── packaging/
│   ├── superbrowser.spec       (PyInstaller)
│   ├── installer.iss           (Inno Setup)
│   ├── build.py
│   ├── version_info.txt
│   └── README.md
├── scripts/
│   └── verify_m0.ps1
├── src/
│   ├── api/                    [FastAPI Application]
│   │   ├── main.py             <-- MAIN ENTRY POINT
│   │   ├── routes/
│   │   │   ├── health.py
│   │   │   ├── profiles.py
│   │   │   ├── sessions.py
│   │   │   ├── bookmarks.py
│   │   │   ├── extensions.py
│   │   │   ├── anti_detect.py
│   │   │   ├── logs.py
│   │   │   ├── tls_profiles.py
│   │   │   ├── dns_resolvers.py
│   │   │   ├── native_shim.py
│   │   │   └── os_helper.py
│   │   └── schemas/
│   │       └── profiles.py
│   ├── anti_detect/            [M3 Anti-Detection Module]
│   │   ├── presets.py
│   │   ├── script_generator.py
│   │   ├── seed_manager.py
│   │   ├── validator.py
│   │   └── templates/          (JS injection templates)
│   ├── cli/
│   │   └── sb.py               [CLI Entry Point]
│   ├── core/
│   │   ├── lock_manager.py
│   │   └── playwright_manager.py
│   ├── db/
│   │   ├── models.py
│   │   ├── repository.py
│   │   ├── migration_runner.py
│   │   ├── profile_repository.py
│   │   ├── run_instance_repository.py
│   │   ├── bookmark_repository.py
│   │   ├── extension_pack_repository.py
│   │   ├── anti_detection_policy_repository.py
│   │   ├── tls_profile_repository.py
│   │   ├── dns_resolver_repository.py
│   │   ├── native_shim_instance_repository.py
│   │   ├── os_helper_action_repository.py
│   │   └── migrations/         (13 SQL files)
│   ├── engine/
│   │   └── controller.py
│   ├── native_client/
│   │   ├── shim_client.py      [NativeShim HTTP client]
│   │   └── os_helper_client.py [OSHelper subprocess wrapper]
│   ├── playwright/
│   │   └── runner.py
│   ├── logging/
│   │   └── logger.py
│   ├── storage/                (empty)
│   └── utils/                  (empty)
├── tests/
│   ├── conftest.py
│   ├── test_m2_features.py
│   ├── unit/
│   │   ├── test_health.py
│   │   ├── test_migrations.py
│   │   ├── test_anti_detect.py
│   │   └── test_anti_detect_api.py
│   ├── integration/
│   │   ├── test_profiles_api.py
│   │   └── test_anti_detect_injection.py
│   └── e2e/
│       └── test_full_flow.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 2. Backend Entry Point

**File:** `src/api/main.py`
**App Object:** `app = create_app()` (line 184)
**Server Run:** `uvicorn "src.api.main:app"` (line 200-206)

### Evidence (from main.py)

```python
# Line 183-184
# Create the application instance
app = create_app()

# Line 200-206
def run_server(...):
    uvicorn.run(
        "src.api.main:app",
        host=host,
        port=port,
        ...
    )
```

## 3. Key Modules Identification

### Profile Management
| Component | File Path | Status |
|-----------|-----------|--------|
| API Routes | `src/api/routes/profiles.py` | Implemented (701 lines) |
| Repository | `src/db/profile_repository.py` | Implemented |
| Models | `src/db/models.py:44-71` | Implemented |

### Session Restore
| Component | File Path | Status |
|-----------|-----------|--------|
| API Routes | `src/api/routes/sessions.py` | Implemented (809 lines) |
| Playwright | `src/core/playwright_manager.py` | Implemented (656 lines) |

### Logging/Audit
| Component | File Path | Status |
|-----------|-----------|--------|
| API Routes | `src/api/routes/logs.py` | Stub (returns empty) |
| Logger Setup | `src/logging/logger.py` | Implemented |
| Audit Model | `src/db/models.py:223-237` | Defined |

### NativeShim / OSHelper Integration
| Component | File Path | Status |
|-----------|-----------|--------|
| Shim Client | `src/native_client/shim_client.py` | HTTP Client (464 lines) |
| OSHelper Client | `src/native_client/os_helper_client.py` | Subprocess wrapper (490 lines) |
| Native Shim (Rust) | `native/network-shim/` | Placeholder only |
| OS Helper (Go) | `native/os-helper/` | Placeholder only |

### Anti-Detection (M3)
| Component | File Path | Status |
|-----------|-----------|--------|
| API Routes | `src/api/routes/anti_detect.py` | Implemented (610 lines) |
| Script Generator | `src/anti_detect/script_generator.py` | Implemented (230 lines) |
| Presets | `src/anti_detect/presets.py` | Implemented |
| Validator | `src/anti_detect/validator.py` | Implemented |
| Seed Manager | `src/anti_detect/seed_manager.py` | Implemented |

## 4. Database Architecture

**Engine:** SQLite (aiosqlite)
**Database Path Pattern:**
- Windows: `%ProgramData%\SuperBrowser\data\superbrowser.sqlite`
- Dev: `~/.superbrowser/data/superbrowser.sqlite`

**Tables (13 migrations):**
1. settings
2. profiles
3. anti_detection_policies
4. run_instances
5. tls_profiles
6. dns_resolvers
7. native_shim_instances
8. os_helper_actions
9. fingerprint_db_entries
10. audit_events
11. jobs
12. bookmarks
13. extension_packs + profile_extension_packs

## 5. API Route Summary

**Prefix:** `/api/v1`

| Tag | Endpoints | Status |
|-----|-----------|--------|
| Health | 2 | Implemented |
| Profiles | 10+ | Implemented |
| Sessions | 4 | Implemented |
| Bookmarks | 6 | Implemented |
| Extensions | 5 | Implemented |
| Anti-Detection | 8 | Implemented |
| Logs | 2 | Stub (empty returns) |
| TLS Profiles | 4 | Route exists |
| DNS Resolvers | 4 | Route exists |
| Native Shim | 4 | Route exists |
| OS Helper | 4 | Route exists |

## Conclusions

1. **Well-structured modular architecture** with clear separation of concerns
2. **FastAPI** handles all API routing with versioned endpoints
3. **Playwright** manages browser automation with persistent contexts
4. **SQLite** with migration system for data persistence
5. **Native components** (NativeShim/OSHelper) are M4 placeholders - Python clients exist but native executables do not
6. **Anti-detection** module is substantially implemented (M3)
