# 15. Native API Surface Proof

## Summary

Native endpoints (NativeShim, OS Helper) require authentication and connect to external services that are **NOT RUNNING**.

## Evidence

### NativeShim Status Probe

**Request:**
```python
httpx.get('http://127.0.0.1:8765/api/v1/native-shim/status')
```

**Response:** `401 Unauthorized`
```json
{"error":{"code":"AUTH_MISSING","message":"Missing X-Local-Token header"}}
```

### OS Helper Status Probe

**Request:**
```python
httpx.get('http://127.0.0.1:8765/api/v1/os-helper/status')
```

**Response:** `401 Unauthorized`
```json
{"error":{"code":"AUTH_MISSING","message":"Missing X-Local-Token header"}}
```

## Native Service Architecture

### NativeShim Client

**File:** `src/native_client/shim_client.py`

- Expects Windows service at `http://127.0.0.1:10000`
- Service name: `SuperBrowserNativeShim`
- Uses `sc start/stop` commands for service control
- Handles TLS/JA3 fingerprint spoofing
- Manages per-profile proxy endpoints
- DNS resolver configuration

**Start Service Code:**
```python
result = subprocess.run(
    ["sc", "start", "SuperBrowserNativeShim"],
    capture_output=True,
    text=True,
    timeout=30,
)
```

### OS Helper Client

**File:** `src/native_client/os_helper_client.py`

Manages:
- MAC address changes
- Device name changes
- Firewall rule management
- Action rollback

All operations require admin elevation.

## API Endpoints (Documented but Auth-Protected)

### NativeShim Endpoints

| Endpoint | Method | Purpose | Auth Required |
|----------|--------|---------|---------------|
| `/native-shim/status` | GET | Service status | Yes |
| `/native-shim/start` | POST | Start service | Yes |
| `/native-shim/stop` | POST | Stop service | Yes |
| `/native-shim/endpoints` | GET | List endpoints | Yes |
| `/native-shim/endpoints` | POST | Allocate endpoint | Yes |
| `/native-shim/endpoints/{id}` | GET | Get endpoint | Yes |
| `/native-shim/endpoints/{id}` | DELETE | Release endpoint | Yes |

### OS Helper Endpoints

| Endpoint | Method | Purpose | Auth Required |
|----------|--------|---------|---------------|
| `/os-helper/status` | GET | Service status | Yes |
| `/os-helper/adapters` | GET | List network adapters | Yes |
| `/os-helper/mac-change` | POST | Change MAC address | Yes |
| `/os-helper/device-name` | POST | Change device name | Yes |
| `/os-helper/firewall-rules` | POST | Add firewall rules | Yes |
| `/os-helper/actions` | GET | List actions | Yes |
| `/os-helper/actions/{id}/rollback` | POST | Rollback action | Yes |
| `/os-helper/profiles/{id}/rollback` | POST | Rollback all profile actions | Yes |

## Authentication Requirement

All native endpoints require `X-Local-Token` header:
```
X-Local-Token: <token>
```

This token is generated when the native services start and shared with the Python server.

## Service Status

| Component | Expected Port | Running |
|-----------|--------------|---------|
| NativeShim | 10000 | **NO** |
| OS Helper | N/A | **NO** |
| Python API | 8765 | YES |

## Conclusion

**NATIVE SERVICES ARE STUB/PLANNED**

The Python API layer is complete:
- Route handlers exist
- Schema validation works
- Client code exists

But the native services are not available:
- No `SuperBrowserNativeShim` Windows service installed
- No OS Helper service running
- All endpoints return 401 (auth required for external services)

This matches the "M4 milestone" comments in the source code:
```python
"""
Implementation: M4 milestone
"""
```

The native functionality (TLS spoofing, MAC changing, firewall rules) requires building and installing native Windows components that do not yet exist.
