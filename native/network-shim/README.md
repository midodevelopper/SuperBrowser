# NativeShim - Network Proxy Service

TLS/JA3 fingerprint manipulation and DNS proxy service for Super Browser.

## Overview

NativeShim is a Windows Service that provides per-profile network manipulation:

- **TLS/JA3 Fingerprinting**: Customize TLS handshake characteristics
- **DNS Resolution**: Per-profile DNS with DoH/DoT support
- **STUN/TURN Interception**: WebRTC ICE candidate rewriting
- **Port Management**: Allocates proxy endpoints from port pool 10000-10100

## Architecture

```
                    ┌─────────────────────────────────┐
                    │       NativeShim Service        │
                    │    (SuperBrowserNativeShim)     │
                    ├─────────────────────────────────┤
                    │                                 │
┌─────────┐         │  ┌───────────────────────────┐  │
│ Engine  │◄───────►│  │    Control API (REST)     │  │
└─────────┘         │  │    localhost:10000        │  │
                    │  └───────────────────────────┘  │
                    │                                 │
                    │  ┌───────────────────────────┐  │
                    │  │   Per-Profile Proxies     │  │
┌─────────┐         │  │   Ports 10001-10100       │  │
│ Browser │◄───────►│  │   (TLS + DNS forwarding)  │  │
└─────────┘         │  └───────────────────────────┘  │
                    │                                 │
                    └─────────────────────────────────┘
```

## Implementation

Language: **Rust** (chosen for safety and performance)

### Key Dependencies

- `tokio` - Async runtime
- `rustls` - TLS implementation
- `trust-dns` - DNS resolution
- `windows-service` - Windows Service support

## Port Range

- **10000**: Control API
- **10001-10100**: Per-profile proxy endpoints (100 profiles max)

## Status

**Implementation: M4 milestone**

This is a placeholder. Full implementation will include:
- Rust project setup (Cargo.toml)
- Windows Service registration
- Control API specification
- TLS fingerprint customization
- DNS resolver configuration
- STUN/TURN interception

## Development

```bash
# Build (when implemented)
cd native/network-shim
cargo build --release

# Install as service (when implemented)
.\target\release\native-shim.exe install
```
