# Native Build Probe

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. Native Folders Structure

### Discovery
```
native/
├── network-shim/         # Rust - NativeShim
│   ├── Cargo.toml
│   └── src/
│       ├── main.rs
│       ├── lib.rs
│       ├── config.rs
│       ├── control_api.rs
│       ├── proxy.rs
│       ├── tls/
│       │   ├── mod.rs
│       │   └── ja3.rs
│       ├── dns/
│       │   ├── mod.rs
│       │   └── doh.rs
│       └── stun/
│           └── mod.rs
│
└── os-helper/            # Go - OSHelper
    ├── go.mod
    └── src/
        └── main.go
```

## 2. Binary Search

### Search for .exe Files
```bash
find native/ -name "*.exe"
# Result: No files found
```

### Search for Build Artifacts
```bash
find native/ -name "target" -type d
# Result: No files found
```

**NO COMPILED BINARIES EXIST**

## 3. NativeShim (Rust) Analysis

### Cargo.toml
```toml
[package]
name = "network-shim"
version = "0.1.0"
edition = "2021"

[dependencies]
tokio = { version = "1", features = ["full", "sync", "signal"] }
rustls = "0.23"
tokio-rustls = "0.26"
hickory-resolver = "0.24"
axum = { version = "0.7", features = ["macros"] }
windows-service = "0.7"
# ... more dependencies
```

### Source Files (10 files)
```
main.rs        (205 lines)
lib.rs
config.rs
control_api.rs
proxy.rs
tls/mod.rs
tls/ja3.rs
dns/mod.rs
dns/doh.rs
stun/mod.rs
```

### Features Implemented (in source)
- Windows service support
- Control API (HTTP server)
- TLS/JA3 fingerprinting
- DNS-over-HTTPS
- STUN/WebRTC handling

### Build Command (NOT EXECUTED)
```bash
cd native/network-shim
cargo build --release
# Would output: target/release/network-shim.exe
```

**NOT EXECUTED** - Would require Rust toolchain and modify filesystem

## 4. OSHelper (Go) Analysis

### go.mod
```go
module github.com/superbrowser/os-helper

go 1.21

require (
    golang.org/x/sys v0.15.0
)
```

### Source File
```
main.go (487 lines)
```

### Commands Supported
```go
case "status":        // Check helper status
case "mac-change":    // Change MAC address
case "device-name":   // Change device name
case "firewall-add":  // Add firewall rules
case "firewall-remove": // Remove firewall rules
case "rollback":      // Rollback an action
case "adapters":      // List network adapters
```

### Build Command (NOT EXECUTED)
```bash
cd native/os-helper
go build -o os-helper.exe ./src
# Would output: os-helper.exe
```

**NOT EXECUTED** - Would require Go toolchain and modify filesystem

## 5. Health Check Evidence

### API Response
```json
{
  "native_shim": "not_installed",
  "os_helper": "not_installed"
}
```

**Both components report as not_installed**

## 6. Client Code Exists

### NativeShim Client
`src/native_client/shim_client.py` (464 lines)
- HTTP client for NativeShim API
- Expects service on localhost

### OSHelper Client
`src/native_client/os_helper_client.py` (490 lines)
- Subprocess wrapper for os-helper.exe
- Expects binary at `{ProgramFiles}\SuperBrowser\native\os-helper.exe`

## 7. Summary Matrix

| Component | Source | Binary | Client | API Routes |
|-----------|--------|--------|--------|------------|
| NativeShim | YES (10 files) | NO | YES | YES |
| OSHelper | YES (1 file) | NO | YES | YES |

## 8. Build Requirements

### NativeShim
- Rust toolchain (stable)
- Windows SDK (for windows-service crate)
- Target: x86_64-pc-windows-msvc

### OSHelper
- Go 1.21+
- Target: Windows (for PowerShell execution)

## Conclusions

1. **Source code is COMPLETE** for both components
2. **NO compiled binaries exist** in repository
3. **NO target/ build directories** present
4. **Clients and API routes exist** and are ready
5. **Build NOT attempted** - would modify filesystem
6. **Health check confirms** not_installed status
7. **M4 milestone required** to build and deploy
