# 2. Locked Decisions (IMMUTABLE)

> **⚠️ GOVERNANCE RULE:** No change to locked decisions without written owner approval. All changes must be recorded in `CHANGELOG.md` and justified in ADRs.

---

## 2.1 Runtime Environment

| Decision | Value | Status |
|----------|-------|--------|
| Python Version | **3.11** | ✓ Locked |

> **Dev Note:** Development may use newer Python versions (e.g., 3.14.x) for testing; production target remains 3.11.
| Playwright Version | **>=1.40,<1.55** | ✓ Locked |
| Target Platform | GCP Windows Server VM (Administrator) | ✓ Locked |
| UAC Behavior | ONE time during installation | ✓ Locked |

## 2.2 Install & Data Paths

| Path Type | Location | Status |
|-----------|----------|--------|
| Binaries | `%ProgramFiles%\SuperBrowser\` | ✓ Locked |
| Data/DB/Logs | `%ProgramData%\SuperBrowser\` | ✓ Locked |
| Database File | `%ProgramData%\SuperBrowser\data\superbrowser.sqlite` | ✓ Locked |
| Config File | `%ProgramData%\SuperBrowser\config.json` | ✓ Locked |
| Token Files | `%ProgramData%\SuperBrowser\*.token` | ✓ Locked |
| Profiles | `%ProgramData%\SuperBrowser\data\profiles\{profile_id}\` | ✓ Locked |
| Exports | `%ProgramData%\SuperBrowser\exports\` | ✓ Locked |
| Logs | `%ProgramData%\SuperBrowser\logs\` | ✓ Locked |
| DB Backups | `%ProgramData%\SuperBrowser\data\backups\` | ✓ Locked |

## 2.3 Concurrency

| Setting | Value | Status |
|---------|-------|--------|
| Default max concurrent profiles | **10** | ✓ Locked |
| Hard max | **15** | ✓ Locked |
| Behavior | Queue starts beyond default; never exceed hard max | ✓ Locked |

## 2.4 Packaging

| Decision | Value | Status |
|----------|-------|--------|
| EXE Creation | PyInstaller (onedir) | ✓ Locked |
| Installer | Inno Setup (.iss) | ✓ Locked |
| Playwright Browsers | Post-install via `--install-playwright` | ✓ Locked |

## 2.5 Retention

| Data Type | Retention Period | Status |
|-----------|------------------|--------|
| Logs | 30 days | ✓ Locked |
| Audit Events | 365 days | ✓ Locked |
| Playwright Traces | 7 days | ✓ Locked |
| DB Backups | Last 10 backups | ✓ Locked |

## 2.6 CI/CD

| Decision | Value | Status |
|----------|-------|--------|
| Platform | GitHub Actions | ✓ Locked |
| Runner | Self-hosted on VM | ✓ Locked |
| Labels | `self-hosted, windows, x64, lab-vm` | ✓ Locked |

## 2.7 Native Helpers

| Decision | Value | Status |
|----------|-------|--------|
| NativeShim | **YES** for MVP | ✓ Locked |
| NativeShim runtime | Single Windows Service | ✓ Locked |
| NativeShim ports | 10000-10100 (101 ports) | ✓ Locked |
| OSHelper | **YES** for MVP | ✓ Locked |
| Firewall changes | **Opt-in only** (`--apply-firewall`) | ✓ Locked |

## 2.8 Engine Runtime

| Decision | Value | Status |
|----------|-------|--------|
| Engine runtime model | Windows Service (`SuperBrowserEngine`) | ✓ Locked |
| Service startup | Auto-start (delayed), depends on NativeShim | ✓ Locked |

## 2.9 Security

| Decision | Value | Status |
|----------|-------|--------|
| DPAPI Scope | Machine-scope | ✓ Locked |
| Token storage | Separate files with restricted ACL | ✓ Locked |
| Tracing default | OFF (enable on-failure or via `--trace`) | ✓ Locked |

## 2.10 Database

| Decision | Value | Status |
|----------|-------|--------|
| Migration backups | Automatic before every migration | ✓ Locked |
| Pagination model | limit/offset | ✓ Locked |

## 2.11 Mobile Support

| Decision | Value | Status |
|----------|-------|--------|
| Mobile Emulation | Desktop emulation only (UA + presets) | ✓ Locked |
| Android Emulators | **NOT supported** | ✓ Locked |

## 2.12 Playwright Constraints

These constraints **MUST** be followed:

1. Persistent sessions use `launch_persistent_context(user_data_dir=...)`
2. Each profile MUST have unique `user_data_dir`
3. Browsers cannot launch multiple instances with same `user_data_dir`
4. Engine enforces file locks
5. Use `BrowserContext.add_init_script` for anti-detection injection

## 2.13 API

| Decision | Value | Status |
|----------|-------|--------|
| Framework | FastAPI | ✓ Locked |
| OpenAPI endpoint | `/openapi.json` and `/docs` | ✓ Locked |
| Version prefix | `/api/v1/` | ✓ Locked |

---

*Changes to locked decisions require ADR documentation and owner sign-off.*
