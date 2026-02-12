# Architecture Map Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Backend Entry Point

**File:** `src/api/main.py`
**App Factory:** `create_app()` at line 91
**App Instance:** `app = create_app()` at line 184
**Server Run:** `uvicorn "src.api.main:app"` at line 200-206

### Evidence
```python
# src/api/main.py:91
def create_app() -> FastAPI:

# src/api/main.py:98
app = FastAPI(

# src/api/main.py:184
app = create_app()

# src/api/main.py:209
if __name__ == "__main__":
```

## 2. Router Registration (main.py:163-173)

```python
app.include_router(health.router, prefix=API_V1_PREFIX, tags=["Health"])
app.include_router(profiles.router, prefix=API_V1_PREFIX, tags=["Profiles"])
app.include_router(sessions.router, prefix=API_V1_PREFIX, tags=["Sessions"])
app.include_router(bookmarks.router, prefix=API_V1_PREFIX, tags=["Bookmarks"])
app.include_router(extensions.router, prefix=API_V1_PREFIX, tags=["Extensions"])
app.include_router(anti_detect.router, prefix=API_V1_PREFIX, tags=["Anti-Detection"])
app.include_router(logs.router, prefix=API_V1_PREFIX, tags=["Logs"])
app.include_router(tls_profiles.router, prefix=API_V1_PREFIX, tags=["TLS Profiles"])
app.include_router(dns_resolvers.router, prefix=API_V1_PREFIX, tags=["DNS Resolvers"])
app.include_router(native_shim.router, prefix=API_V1_PREFIX, tags=["Native Shim"])
app.include_router(os_helper.router, prefix=API_V1_PREFIX, tags=["OS Helper"])
```

**11 Router modules registered**

## 3. Key Module Map

| Module | Path | Status | Lines |
|--------|------|--------|-------|
| FastAPI App | `src/api/main.py` | Implemented | ~210 |
| Profiles Routes | `src/api/routes/profiles.py` | Implemented | ~700 |
| Sessions Routes | `src/api/routes/sessions.py` | Implemented | ~809 |
| Anti-Detection Routes | `src/api/routes/anti_detect.py` | Implemented | ~610 |
| Bookmarks Routes | `src/api/routes/bookmarks.py` | Implemented | - |
| Extensions Routes | `src/api/routes/extensions.py` | Implemented | - |
| Logs Routes | `src/api/routes/logs.py` | **STUB** | ~135 |
| Playwright Manager | `src/core/playwright_manager.py` | Implemented | ~656 |
| Lock Manager | `src/core/lock_manager.py` | Implemented | - |
| Engine Controller | `src/engine/controller.py` | **NOT IMPLEMENTED** | 127 |
| NativeShim Client | `src/native_client/shim_client.py` | Implemented | ~464 |
| OSHelper Client | `src/native_client/os_helper_client.py` | Implemented | ~490 |

## 4. CLI Entry Point

**File:** `src/cli/sb.py`
**Entry:** `if __name__ == "__main__":` at line 550

## 5. Database Architecture

**Engine:** SQLite (aiosqlite)
**Migrations:** 13 SQL files in `src/db/migrations/`
**Database Path:**
- Windows: `%ProgramData%\SuperBrowser\data\superbrowser.sqlite`
- Dev: `~/.superbrowser/data/superbrowser.sqlite`

## 6. Data Paths

| Path | Purpose |
|------|---------|
| `%ProgramData%\SuperBrowser\data\` | Database |
| `%ProgramData%\SuperBrowser\profiles\` | Browser profiles |
| `%ProgramData%\SuperBrowser\logs\` | Log files |
| `%ProgramData%\SuperBrowser\exports\` | Session exports |

## 7. Directory Structure

```
src/
├── api/                    [FastAPI Application]
│   ├── main.py             <- ENTRY POINT
│   ├── routes/             <- 11 route modules
│   └── schemas/
├── anti_detect/            [M3 Anti-Detection]
│   ├── presets.py
│   ├── script_generator.py
│   ├── seed_manager.py
│   ├── validator.py
│   └── templates/
├── cli/                    [CLI Entry]
│   └── sb.py
├── core/                   [Business Logic]
│   ├── lock_manager.py
│   └── playwright_manager.py
├── db/                     [Database Layer]
│   ├── migrations/         (13 SQL files)
│   ├── models.py
│   └── *_repository.py     (10 repositories)
├── engine/                 [MOSTLY STUB]
│   └── controller.py
├── logging/
│   └── logger.py
├── native_client/          [M4 Clients - No Binaries]
│   ├── shim_client.py
│   └── os_helper_client.py
└── playwright/
    └── runner.py
```

## Conclusions

1. **Well-structured modular architecture**
2. **FastAPI with 11 routers** handling all API routes
3. **Playwright Manager** is the REAL profile start/stop implementation
4. **Engine Controller is NOT IMPLEMENTED** - raises NotImplementedError
5. **Native clients exist** but native binaries do NOT exist
