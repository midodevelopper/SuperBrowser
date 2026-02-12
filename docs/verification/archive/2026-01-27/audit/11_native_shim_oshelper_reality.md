# NativeShim and OSHelper Reality Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Overview

| Component | Language | Purpose | Binary Exists? |
|-----------|----------|---------|----------------|
| NativeShim | Rust | TLS/JA3, DNS fingerprinting | ❌ NO |
| OSHelper | Go | Elevated operations (MAC, firewall) | ❌ NO |

## 2. NativeShim (Rust)

### Source Files Found

```
native/network-shim/
├── Cargo.toml
└── src/
    ├── main.rs        (205 lines)
    ├── lib.rs
    ├── config.rs
    ├── control_api.rs
    ├── proxy.rs
    ├── tls/
    │   ├── mod.rs
    │   └── ja3.rs
    ├── dns/
    │   ├── mod.rs
    │   └── doh.rs
    └── stun/
        └── mod.rs
```

### Cargo.toml Dependencies
```toml
[dependencies]
tokio = { version = "1", features = ["full", "sync", "signal"] }
rustls = "0.23"
tokio-rustls = "0.26"
hickory-resolver = "0.24"  # DNS
axum = { version = "0.7", features = ["macros"] }  # HTTP server
windows-service = "0.7"  # Windows service support
```

### Key Features (from source)
- **Windows Service:** Can run as `SuperBrowserNativeShim` service
- **Control API:** HTTP server on localhost (configurable port)
- **TLS/JA3:** JA3 fingerprint customization
- **DNS:** DNS-over-HTTPS support
- **STUN:** WebRTC handling

### main.rs Analysis
```rust
// Lines 28-29
const SERVICE_NAME: &str = "SuperBrowserNativeShim";
const SERVICE_TYPE: ServiceType = ServiceType::OWN_PROCESS;

// Can run as:
// 1. Windows service (--service flag)
// 2. Standalone (development mode)
```

### Binary Status

```bash
# Search for compiled binaries
find native/ -name "*.exe" -o -name "target"
# Result: No files found
```

**CRITICAL:** Source code EXISTS but NO compiled binary!

## 3. OSHelper (Go)

### Source Files Found

```
native/os-helper/
├── go.mod
└── src/
    └── main.go    (487 lines)
```

### go.mod
```go
module github.com/superbrowser/os-helper

go 1.21

require (
    golang.org/x/sys v0.15.0
)
```

### Commands Supported (from main.go)
```go
// Lines 63-91
switch command {
case "status":       // Check helper status
case "mac-change":   // Change MAC address
case "device-name":  // Change device name
case "firewall-add": // Add firewall rules
case "firewall-remove": // Remove firewall rules
case "rollback":     // Rollback an action
case "adapters":     // List network adapters
}
```

### PowerShell Scripts Required
- `get-adapter-info.ps1`
- `change-mac.ps1`
- `change-device-name.ps1`
- `add-firewall-rule.ps1`
- `remove-firewall-rule.ps1`
- `rollback.ps1`

### Binary Status

```bash
# Search for compiled binaries
ls native/os-helper/*.exe
# Result: No files found
```

**CRITICAL:** Source code EXISTS but NO compiled binary!

## 4. Python Client Code

### NativeShim Client (src/native_client/shim_client.py)

```python
# Client exists and expects to connect to:
# http://127.0.0.1:{port}/
```

### OSHelper Client (src/native_client/os_helper_client.py)

```python
# Client exists and expects to run:
# os-helper.exe <command> [args...]
```

## 5. API Routes

### NativeShim Routes (src/api/routes/native_shim.py)

Endpoints expecting native shim:
- `/native-shim/instances` - List running instances
- `/native-shim/instances/{id}` - Get instance
- `/native-shim/status` - Get status

### OSHelper Routes (src/api/routes/os_helper.py)

Endpoints expecting os-helper:
- `/os-helper/status` - Get status
- `/os-helper/actions` - List actions
- `/os-helper/execute` - Execute operation

## 6. Health Check Evidence

```json
// From /api/v1/health
{
  "native_shim": "not_installed",
  "os_helper": "not_installed"
}
```

## 7. Build Requirements

### To Build NativeShim
```bash
cd native/network-shim
cargo build --release
# Output: target/release/network-shim.exe
```

Requirements:
- Rust toolchain
- Windows SDK (for windows-service crate)

### To Build OSHelper
```bash
cd native/os-helper
go build -o os-helper.exe ./src
# Output: os-helper.exe
```

Requirements:
- Go 1.21+
- Windows (for PowerShell execution)

## 8. Gap Analysis

### What Exists

| Item | Status |
|------|--------|
| Rust source code | ✅ Complete (10 files) |
| Go source code | ✅ Complete (1 file) |
| Cargo.toml | ✅ Present |
| go.mod | ✅ Present |
| Python clients | ✅ Present |
| API routes | ✅ Present |
| DB repositories | ✅ Present |

### What's Missing

| Item | Status |
|------|--------|
| network-shim.exe | ❌ Not built |
| os-helper.exe | ❌ Not built |
| target/ directory | ❌ Not present |
| PowerShell scripts | ❓ Not verified |
| CI build jobs | ❌ Not configured |

## 9. Milestone Mapping

Per documentation, native components are **M4 features**:

| Milestone | Status | Native Required |
|-----------|--------|-----------------|
| M0-M1 | ✅ Complete | No |
| M2 | ✅ Complete | No |
| M3 | ✅ Complete | No |
| M4 | ⏳ Pending | **Yes** |

## 10. Conclusion

**NativeShim:**
- Source: ✅ COMPLETE (Rust, 10 files)
- Binary: ❌ NOT BUILT
- Functionality: TLS/JA3, DNS, STUN fingerprinting

**OSHelper:**
- Source: ✅ COMPLETE (Go, 487 lines)
- Binary: ❌ NOT BUILT
- Functionality: MAC change, device name, firewall rules

**Summary:** Both native components have COMPLETE source code but NO compiled binaries. This is expected as M4 has not been executed. Building requires Rust toolchain and Go 1.21+.
