# Features Implemented vs Documentation

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## Feature Matrix

| Feature | Evidence | Status | Notes |
|---------|----------|--------|-------|
| **Profile CRUD** | `profiles.py:69-275` | ✅ Implemented | Full CRUD working |
| **Profile Clone** | `profiles.py:450-508` | ✅ Implemented | POST /profiles/{id}/clone |
| **Profile Start** | `profiles.py:282-351`, `playwright_manager.py:65-196` | ✅ Implemented | Via PlaywrightManager |
| **Profile Stop** | `profiles.py:358-405`, `playwright_manager.py:197-250` | ✅ Implemented | Via PlaywrightManager |
| **Profile Status** | `profiles.py:412-443` | ✅ Implemented | GET /profiles/{id}/status |
| **Bulk Create JSON** | `profiles.py:530-591` | ✅ Implemented | POST /profiles/bulk |
| **Bulk Create CSV** | `profiles.py:593-701` | ✅ Implemented | POST /profiles/bulk/csv |
| **Session Export** | `sessions.py:129-214` | ✅ Implemented | Storage-state export |
| **Session Import** | `sessions.py:221-295` | ✅ Implemented | Storage-state import |
| **Session Restore** | `sessions.py:302-407` | ✅ Implemented | Start with saved state |
| **Cookie Management** | `sessions.py:414-675` | ✅ Implemented | Get/Import/Export |
| **Cookie Collector WS** | `sessions.py:682-809` | ✅ Implemented | WebSocket streaming |
| **Bookmarks CRUD** | `bookmarks.py` | ✅ Implemented | 8 endpoints |
| **Extension Packs** | `extensions.py` | ✅ Implemented | 8 endpoints |
| **Anti-Detection Policies** | `anti_detect.py:128-360` | ✅ Implemented | Full CRUD |
| **Anti-Detection Presets** | `presets.py` | ✅ Implemented | qa/balanced/aggressive |
| **Script Generator** | `script_generator.py` | ✅ Implemented | JS injection code |
| **Seed Manager** | `seed_manager.py` | ✅ Implemented | Deterministic RNG |
| **Validator** | `validator.py` | ✅ Implemented | Config validation |
| **JS Injection** | `playwright_manager.py:575-636` | ✅ Implemented | add_init_script() |
| **Lock Manager** | `lock_manager.py` | ✅ Implemented | File-based locking |
| **Logs Query** | `logs.py:69-100` | ❌ STUB | Returns empty array |
| **Audit Query** | `logs.py:103-135` | ❌ STUB | Returns empty array |
| **Audit Write** | `logger.py:144-163` | ⚠️ Partial | Log function exists, no DB write |
| **Concurrency Limit** | `controller.py:31-32` | ❌ NOT ENFORCED | Variables exist, no enforcement |
| **NativeShim Client** | `shim_client.py` | ✅ Implemented | HTTP client (464 lines) |
| **NativeShim Binary** | `native/network-shim/` | ❌ PLACEHOLDER | Cargo.toml only, no build |
| **OSHelper Client** | `os_helper_client.py` | ✅ Implemented | Subprocess wrapper (490 lines) |
| **OSHelper Binary** | `native/os-helper/` | ❌ PLACEHOLDER | go.mod only, no build |
| **Proxy Support** | `playwright_manager.py:519-529` | ✅ Implemented | Per-profile proxy |
| **Cloud Sync** | - | ❌ NOT IMPLEMENTED | No code found |
| **GUI/Electron** | - | ❌ NOT IMPLEMENTED | No folders exist |

## Evidence Commands

### Concurrency Variables Found
```bash
grep -n "MAX_CONCURRENCY\|concurrency\|_hard_max\|15" src/engine/controller.py
```
```
23:    - Manage concurrency limits
32:    self._hard_max = 15
56:    # 1. Check concurrency limits
```

**But enforcement is NOT IMPLEMENTED:**
```python
# src/engine/controller.py:55-66
async def start_profile(...):
    # TODO: Implement in M1
    # 1. Check concurrency limits
    ...
    raise NotImplementedError("Profile start not implemented in M0")
```

### Logs/Audit Stub Evidence
```python
# src/api/routes/logs.py:94-100
# TODO: Implement log file reading in M1/M2
# For now, return empty response
return LogsResponse(logs=[], total=0, has_more=False)
```

## API Endpoint Test Results

| Endpoint | Result |
|----------|--------|
| `/api/v1/health` | ✅ Returns healthy |
| `/api/v1/profiles` | ✅ Returns profiles |
| `/api/v1/anti-detection/presets` | ✅ Returns presets |
| `/api/v1/logs` | ⚠️ Returns `{"logs":[],"total":0}` |
| `/api/v1/audit` | ⚠️ Returns `{"events":[],"total":0}` |

## Conclusions

1. **M0-M3 core features are implemented** in Python
2. **Concurrency limit NOT ENFORCED** - `EngineController` methods raise NotImplementedError
3. **Logs/Audit are STUBS** - return empty, TODO comments
4. **Native components are PLACEHOLDERS** - clients exist, binaries don't
5. **No Cloud Sync** - not implemented
6. **No GUI** - no Electron/Tauri code exists
