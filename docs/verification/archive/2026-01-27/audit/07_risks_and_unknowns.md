# Risks and Unknowns Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Items That Could Not Be Verified

| Item | Reason | Impact |
|------|--------|--------|
| Native binary execution | Binaries don't exist | M4 features blocked |
| Service registration | No installer tested | Deployment unknown |
| Concurrency under load | No load testing | Stability unknown |
| Audit event DB writes | No write code found | Compliance gap |

## 2. Command Failures

| Command | Error | Impact |
|---------|-------|--------|
| `git status` | Not a git repository | No version control |
| `playwright.__version__` | AttributeError | Version unknown |

## 3. Documentation vs Code Mismatches

| Documentation | Reality | Gap |
|---------------|---------|-----|
| M2/M3 "Pending" (README) | Implemented | Docs outdated |
| Static OpenAPI: ~20 paths | Live API: 54 paths | Major gap |
| Concurrency 10/15 enforced | Not implemented | Feature missing |
| Logs/Audit endpoints | Return empty stubs | Feature missing |
| EngineController | Raises NotImplementedError | Not used |

## 4. Missing Environment Variables

| Variable | Default | Required For |
|----------|---------|--------------|
| `SB_DEV_TOKEN` | `local-token-placeholder` | API auth |
| `SB_DB_PATH` | Platform default | Custom DB |
| `SB_LOG_LEVEL` | `INFO` | Log verbosity |

**Risk:** Default token is insecure for any non-local deployment.

## 5. Technical Debt

### Critical
| Item | Location | Impact |
|------|----------|--------|
| `EngineController` not implemented | `engine/controller.py` | Dead code |
| Logs endpoint stub | `routes/logs.py:94-100` | No log viewing |
| Audit endpoint stub | `routes/logs.py:128-134` | No audit viewing |
| No audit DB writes | Entire codebase | No audit trail |

### High
| Item | Location | Impact |
|------|----------|--------|
| Concurrency not enforced | `controller.py:31-32` | Resource exhaustion |
| Native binaries missing | `native/` | M4 blocked |
| Static OpenAPI outdated | `docs/api/openapi.yaml` | API documentation |

### Medium
| Item | Location | Impact |
|------|----------|--------|
| Empty directories | `src/storage/`, `src/utils/` | Code smell |
| No git repository | Root | Version control |

## 6. Security Considerations

| Area | Status | Risk Level |
|------|--------|------------|
| Single shared token | Active | LOW (local-only) |
| No user roles | By design | LOW (single-user) |
| No DB encryption | Active | MEDIUM |
| Proxy passwords in config | Plain text | MEDIUM |
| Native service privileges | SYSTEM/Admin | HIGH (when M4) |

## 7. Dependency Risks

| Package | Version | Risk |
|---------|---------|------|
| playwright | >=1.51.0 | Breaking changes possible |
| fastapi | >=0.115.0 | Generally stable |
| Python | 3.14.2 installed | Requires 3.11 per docs |

**Warning:** Installed Python 3.14.2 may have compatibility issues with Python 3.11 targeted codebase.

## 8. Top 5 Blockers for Next Cycle

1. **No Git Repository** - Cannot track changes, no history
2. **Native Binaries Not Built** - M4 features blocked
3. **GUI Does Not Exist** - Entire Electron/Tauri layer missing
4. **Concurrency Not Enforced** - System can overload
5. **Logs/Audit Stubs** - No operational visibility

## 9. Recommendations

### Immediate (Before Next Cycle)
1. Initialize git repository
2. Update static OpenAPI from live server
3. Update README milestone status

### For M4
1. Build NativeShim (Rust)
2. Build OSHelper (Go)
3. Implement concurrency enforcement
4. Complete audit logging

### For GUI Cycle
1. Initialize Tauri project
2. Create web UI framework
3. Implement profile management UI
4. Add token management

## 10. Unknown Behaviors

| Area | Unknown |
|------|---------|
| Lock recovery on crash | Untested in audit |
| Multiple simultaneous starts | No concurrency limit |
| Large profile counts | Pagination limits unknown |
| Browser memory under load | Not profiled |
