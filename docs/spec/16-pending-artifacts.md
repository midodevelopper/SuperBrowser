# 16. Pending Artifacts

> **NOTE:** This documents artifacts that are partially implemented or need completion.

---

## 16.1 OpenAPI Specification

**File:** `docs/api/openapi.yaml`

**Status:** ⏳ Needs update

**Current State:**
- Basic structure exists
- Many endpoints missing from spec

**Requirements:**
- OpenAPI v3.0.3 format
- All 56+ endpoints from API specification
- Request/response JSON schemas
- Pagination model (limit/offset with `total`, `has_more`)
- Security scheme: `X-Local-Token` header
- Example responses

---

## 16.2 Native Binaries

### NativeShim (Rust)

**Location:** `native/network-shim/`

**Status:** ⏳ Project structure only

**Current State:**
- Cargo.toml exists
- Basic project skeleton
- No functional code

**Required Features:**
- TLS/JA3 fingerprint manipulation
- Per-profile DNS routing
- STUN/TURN interception
- Port pool management (10000-10100)
- Windows service registration

### OSHelper (Go)

**Location:** `native/os-helper/`

**Status:** ⏳ Project structure only

**Current State:**
- Go module exists
- Basic project skeleton
- PowerShell scripts exist

**Required Features:**
- MAC address spoofing
- Device name spoofing
- Firewall rule management
- Rollback tracking

---

## 16.3 Python Clients (Complete)

These are implemented and working:

| Client | Location | Status |
|--------|----------|--------|
| NativeShim client | `src/native/shim_client.py` | ✅ Complete |
| OSHelper client | `src/native/os_helper_client.py` | ✅ Complete |

---

## 16.4 Packaging Files

### PyInstaller Spec

**File:** `install/pyinstaller.spec`

**Status:** ⏳ Template only

Needs:
- Testing with actual build
- Verification of data files inclusion
- Hidden imports resolution

### Inno Setup Script

**File:** `install/installer.iss`

**Status:** ⏳ Template only

Needs:
- GUID generation
- Path verification
- Service registration testing
- Post-install hook testing

---

## 16.5 Test Fixtures

**Location:** `tests/fixtures/`

**Status:** ⏳ Partially populated

Needs:
- Sample cookie files
- Sample profile configs
- Sample extension packs
- Sample anti-detection policies

---

## 16.6 Documentation

| Document | Status |
|----------|--------|
| API reference | ⏳ OpenAPI needs update |
| CLI reference | ⏳ Needs creation |
| User guide | ⏳ Needs creation |
| Developer guide | ⏳ Needs creation |

