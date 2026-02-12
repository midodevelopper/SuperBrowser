# ADR 0006 — Engine as Windows Service

## Context

FastAPI Engine needs to be running for API availability. Need to decide between:
1. Manual launch by user
2. Windows Service (auto-start)
3. Scheduled task

## Decision

Implement Engine as a **Windows Service** (`SuperBrowserEngine`):

1. **Service model:**
   - FastAPI application running as Windows Service
   - Binds to `127.0.0.1:8000`
   - Service name: `SuperBrowserEngine`

2. **Dependencies:**
   - Depends on `SuperBrowserNativeShim` service
   - Starts after NativeShim is running

3. **Startup:**
   - Auto-starts with Windows (delayed start)
   - After NativeShim service

4. **Management:**
   - CLI can manage service: `sb service start/stop/status`
   - Standard Windows service controls work

## Status

**Accepted (Locked)**

## Consequences

### Positive
- Always available when VM is running
- No user intervention required
- CLI communicates via REST API
- Standard Windows service management

### Negative
- Service must handle headless browser contexts
- More complex debugging (no console output)
- Requires admin to modify service configuration

### Implementation Notes
- Registered at install time by Inno Setup
- Depends on NativeShim service
- Logs to file: `%ProgramData%\SuperBrowser\logs\engine.log`

## Risks

- Service startup failures may be hard to diagnose
- Display access for non-headless mode may require configuration
- Service account permissions need careful setup

