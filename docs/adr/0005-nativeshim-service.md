# ADR 0005 — NativeShim as Windows Service

## Context

NativeShim manages per-profile proxy endpoints for TLS/JA3 fingerprint manipulation and DNS control.

Options considered:
1. Single service managing multiple profiles
2. Per-profile process spawned on demand
3. In-process library

## Decision

Implement NativeShim as a **single Windows Service** (`SuperBrowserNativeShim`):

1. **Service model:**
   - Single process handles all profiles
   - Manages per-profile endpoints internally
   - Port pool: 10000-10100 (101 ports)

2. **Registration:**
   - Registered at install time with one-time UAC
   - Service name: `SuperBrowserNativeShim`

3. **Startup:**
   - Auto-starts with Windows (delayed start)
   - Starts before Engine service

4. **Communication:**
   - Engine communicates via local REST API
   - Mutual authentication via token

## Status

**Accepted (Locked)**

## Consequences

### Positive
- Single process to manage (simpler logging, monitoring)
- No repeated UAC prompts
- Efficient resource sharing across profiles
- Centralized port management

### Negative
- Single point of failure for all profiles
- More complex internal routing
- Requires Rust implementation expertise

### Implementation Notes
- Implemented in Rust for performance
- Located at `native/network-shim/`
- Python client at `src/native/shim_client.py`

## Risks

- Service crash affects all running profiles
- Port exhaustion with many concurrent profiles
- Complexity in per-profile isolation within single process

