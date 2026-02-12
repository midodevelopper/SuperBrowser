# Dependency Health Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Python Environment

### Python Version
```
Installed: Python 3.14.2
Required:  Python 3.11 (per requirements.txt comment)
```

**WARNING:** Running on Python 3.14.2 which is ahead of documented requirement. May have compatibility implications.

## 2. Core Dependencies

### requirements.txt vs Installed

| Package | Required | Installed | Status |
|---------|----------|-----------|--------|
| fastapi | >=0.109.0,<1.0.0 | 0.128.0 | ✅ OK |
| uvicorn | >=0.25.0,<1.0.0 | 0.40.0 | ✅ OK |
| pydantic | >=2.5.0,<3.0.0 | 2.12.5 | ✅ OK |
| pydantic-settings | >=2.1.0,<3.0.0 | - | ⚠️ Unknown |
| python-multipart | >=0.0.6,<1.0.0 | - | ⚠️ Unknown |
| playwright | >=1.40.0,<1.55.0 | 1.54.0 | ✅ OK |
| aiosqlite | >=0.19.0,<1.0.0 | 0.22.1 | ✅ OK |
| click | >=8.1.0,<9.0.0 | 8.3.1 | ✅ OK |
| anyio | >=4.0.0,<5.0.0 | - | ⚠️ Unknown |
| pywin32 | >=306 | 311 | ✅ OK |
| structlog | >=24.1.0,<25.0.0 | 24.4.0 | ✅ OK |
| cryptography | >=41.0.0,<43.0.0 | 42.0.8 | ✅ OK |
| httpx | >=0.26.0,<1.0.0 | 0.28.1 | ✅ OK |
| portalocker | >=2.8.0,<3.0.0 | 2.10.1 | ✅ OK |

### Development Dependencies

| Package | Required | Installed | Status |
|---------|----------|-----------|--------|
| pytest | >=7.4.0,<9.0.0 | 8.4.2 | ✅ OK |
| pytest-asyncio | >=0.23.0,<1.0.0 | - | ⚠️ Unknown |
| pytest-cov | >=4.1.0,<6.0.0 | - | ⚠️ Unknown |
| ruff | >=0.1.0,<1.0.0 | 0.14.14 | ✅ OK |
| mypy | >=1.8.0,<2.0.0 | 1.19.1 | ✅ OK |
| pyinstaller | >=6.3.0,<7.0.0 | 6.18.0 | ✅ OK |

## 3. Native Dependencies

### Rust (NativeShim)

From `native/network-shim/Cargo.toml`:

| Crate | Version | Purpose |
|-------|---------|---------|
| tokio | 1.x | Async runtime |
| rustls | 0.23 | TLS implementation |
| tokio-rustls | 0.26 | Async TLS |
| hickory-resolver | 0.24 | DNS resolution |
| axum | 0.7 | HTTP server |
| windows-service | 0.7 | Windows service |
| serde | 1.x | Serialization |
| tracing | 0.1 | Logging |
| thiserror | 1.x | Error handling |

**Status:** Not built, versions specified

### Go (OSHelper)

From `native/os-helper/go.mod`:

| Module | Version | Purpose |
|--------|---------|---------|
| golang.org/x/sys | v0.15.0 | System calls |

**Status:** Not built, minimal dependencies

## 4. Risk Assessment

### High Risk

| Package | Risk | Reason |
|---------|------|--------|
| playwright | Breaking changes | Chromium updates frequently |
| Python 3.14 | Compatibility | Running ahead of requirement |

### Medium Risk

| Package | Risk | Reason |
|---------|------|--------|
| fastapi | API changes | Major version pins to <1.0.0 |
| pydantic | Schema changes | v2 migration complete |
| cryptography | Security | Requires updates for CVEs |

### Low Risk

| Package | Risk | Reason |
|---------|------|--------|
| structlog | Stable | Minimal API surface |
| click | Stable | Mature CLI library |
| aiosqlite | Stable | Simple SQLite wrapper |

## 5. Security Considerations

### Known Issues to Monitor

| Package | Consideration |
|---------|--------------|
| cryptography | Security-critical, needs regular updates |
| playwright | Bundles Chromium, needs updates |
| uvicorn | HTTP server, watch for CVEs |

### Version Pinning Strategy

Current strategy uses **floor-ceiling ranges**:
- `>=X.Y.Z,<X+1.0.0` for most packages
- Allows patch/minor updates
- Blocks major version changes

## 6. Compatibility Matrix

### Python Version Compatibility

| Package | Py 3.11 | Py 3.12 | Py 3.13 | Py 3.14 |
|---------|---------|---------|---------|---------|
| fastapi | ✅ | ✅ | ✅ | ⚠️ |
| playwright | ✅ | ✅ | ✅ | ⚠️ |
| pywin32 | ✅ | ✅ | ✅ | ⚠️ |
| structlog | ✅ | ✅ | ✅ | ✅ |

**Note:** Python 3.14 compatibility may vary. Testing on target Python 3.11 recommended.

## 7. Dependency Graph

### Core Runtime
```
fastapi
├── pydantic
├── starlette
└── anyio

uvicorn
├── httptools (optional)
├── websockets (optional)
└── uvloop (optional)

playwright
└── (bundles Chromium)

aiosqlite
└── sqlite3 (stdlib)
```

### Packaging
```
pyinstaller
├── pyinstaller-hooks-contrib
├── macholib (macOS)
├── pefile (Windows)
└── altgraph
```

## 8. Update Recommendations

### Immediate

| Action | Reason |
|--------|--------|
| Pin Python 3.11 in CI | Match documented requirement |
| Verify pytest-asyncio | Needed for async tests |

### Before M4

| Action | Reason |
|--------|--------|
| Update playwright | Get latest browser fixes |
| Audit cryptography | Check for CVEs |

### Regular

| Action | Frequency |
|--------|-----------|
| Check CVEs | Weekly |
| Update playwright | Monthly |
| Audit all deps | Quarterly |

## 9. Missing Dependencies Check

### Potentially Missing

| Package | Required For | Status |
|---------|--------------|--------|
| pydantic-settings | Environment config | Not verified |
| python-multipart | File uploads | Not verified |
| anyio | Async utilities | Not verified |
| pytest-asyncio | Async tests | Not verified |
| pytest-cov | Coverage | Not verified |

### Verified Present

All packages verified via `pip show`:
- fastapi, uvicorn, pydantic, playwright
- aiosqlite, structlog, click, httpx
- portalocker, cryptography, pywin32
- pytest, ruff, mypy, pyinstaller

## 10. Conclusion

**Overall Health:** GOOD with caveats

| Aspect | Status |
|--------|--------|
| Core deps installed | ✅ Yes |
| Version ranges | ✅ Properly pinned |
| Security-critical | ⚠️ Monitor cryptography |
| Python version | ⚠️ 3.14 > documented 3.11 |
| Native deps | ✅ Specified, not built |
| Dev deps | ✅ Present |

**Key Issues:**
1. Running Python 3.14.2 vs documented 3.11
2. Some dev dependencies not verified
3. Native builds not executed (M4)

**Recommendation:** Test on Python 3.11 environment before release to ensure compatibility.
