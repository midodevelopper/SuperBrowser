# 18. Appendices

## A. Glossary

| Term | Definition |
|------|------------|
| **Profile** | A browser identity with unique `user_data_dir`, fingerprint config, and session data |
| **Run Instance** | A single browser session lifecycle (start to stop) |
| **Anti-Detection** | Techniques to mask browser fingerprints from detection scripts |
| **NativeShim** | Rust service for TLS/JA3 manipulation and DNS routing |
| **OSHelper** | Go executable for OS-level operations (MAC, device name) |
| **Storage State** | Playwright export containing cookies and localStorage |
| **Policy** | Named anti-detection configuration with selected techniques |
| **Preset** | Pre-configured policy template (QA, Balanced, Aggressive) |
| **Seed** | Deterministic random seed for reproducible fingerprints |

---

## B. Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SB_DEV_TOKEN` | API authentication token | (required) |
| `SB_DATA_DIR` | Override data directory | `%ProgramData%\SuperBrowser\data` |
| `SB_LOG_LEVEL` | Logging level | `info` |
| `SB_HOST` | Engine bind host | `127.0.0.1` |
| `SB_PORT` | Engine bind port | `8000` |

---

## C. HTTP Status Codes

| Code | Usage |
|------|-------|
| 200 | Success (GET, PUT, DELETE) |
| 201 | Created (POST) |
| 202 | Accepted (async operations like start) |
| 400 | Bad request |
| 401 | Unauthorized (invalid/missing token) |
| 404 | Resource not found |
| 409 | Conflict (profile locked) |
| 422 | Validation error |
| 500 | Internal server error |

---

## D. Error Codes

| Code | Description |
|------|-------------|
| `PROFILE_NOT_FOUND` | Profile ID does not exist |
| `PROFILE_LOCKED` | Profile is currently running |
| `PROFILE_NOT_RUNNING` | Profile is not running |
| `VALIDATION_ERROR` | Request validation failed |
| `UNAUTHORIZED` | Authentication failed |
| `INTERNAL_ERROR` | Unexpected server error |
| `CONCURRENCY_LIMIT` | Too many running profiles |
| `LOCK_ACQUISITION_FAILED` | Could not acquire lock |

---

## E. File Extensions

| Extension | Purpose |
|-----------|---------|
| `.sqlite` | SQLite database |
| `.log` | Log files |
| `.json` | JSON configuration/export |
| `.csv` | CSV import/export |
| `.js` | JavaScript injection templates |
| `.lock` | Profile lock files |
| `.token` | Authentication tokens |

---

## F. Port Assignments

| Port | Service |
|------|---------|
| 8000 | Engine REST API |
| 10000-10100 | NativeShim per-profile proxies |

---

## G. Service Names

| Service | Description |
|---------|-------------|
| `SuperBrowserEngine` | Main FastAPI engine |
| `SuperBrowserNativeShim` | Network manipulation service |

---

## H. Related Documents

| Document | Location |
|----------|----------|
| ADRs | `docs/adr/` |
| API Reference | `docs/api/openapi.yaml` |
| User Guide | `docs/user/` |
| Developer Guide | `docs/developer/` |
| Verification Reports | `docs/verification/` |

---

## I. Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-01-25 | Initial specification |
| 1.1 | 2026-01-26 | Split into focused documents |

---

## J. References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Playwright Python](https://playwright.dev/python/)
- [SQLite Documentation](https://sqlite.org/docs.html)
- [PyInstaller Manual](https://pyinstaller.org/en/stable/)
- [Inno Setup Documentation](https://jrsoftware.org/ishelp/)

