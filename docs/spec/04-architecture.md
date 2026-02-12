# 4. Architecture

## 4.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           SUPER BROWSER ENGINE                          │
│                        (Windows Service: SuperBrowserEngine)            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐     │
│  │   FastAPI App   │    │  Playwright     │    │   Anti-Detect   │     │
│  │   (REST + WS)   │◄──►│  Runner         │◄──►│   Module        │     │
│  │   /api/v1/*     │    │  (Python)       │    │   (JS Templates)│     │
│  └────────┬────────┘    └────────┬────────┘    └─────────────────┘     │
│           │                      │                                      │
│  ┌────────▼────────┐    ┌────────▼────────┐    ┌─────────────────┐     │
│  │   Engine        │    │   Storage       │    │   Native Client │     │
│  │   (Lifecycle)   │    │   Manager       │    │   (IPC Control) │     │
│  └────────┬────────┘    └─────────────────┘    └────────┬────────┘     │
│           │                                             │               │
│  ┌────────▼────────────────────────────────────────────▼────────┐      │
│  │                        SQLite Database                        │      │
│  └───────────────────────────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
              ▼                     ▼                     ▼
┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────┐
│    NativeShim       │  │     OSHelper        │  │   CLI (sb.exe)      │
│  (Windows Service)  │  │     (Windows)       │  │   Terminal Control  │
│                     │  │                     │  │                     │
│ • TLS/JA3 shaping   │  │ • MAC change        │  │ • Profile mgmt      │
│ • Per-profile DNS   │  │ • Device name       │  │ • Start/stop        │
│ • STUN/TURN rewrite │  │ • Firewall rules    │  │ • Diagnostics       │
│ • Ports 10000-10100 │  │ • Rollback          │  │ • Service control   │
└─────────────────────┘  └─────────────────────┘  └─────────────────────┘
```

---

## 4.2 Module Breakdown

| Module | Path | Responsibility |
|--------|------|----------------|
| API | `/src/api` | FastAPI endpoints, WebSocket streaming |
| Engine | `/src/engine` | Lifecycle manager, job scheduler, locking |
| Playwright | `/src/playwright` | Browser context management, init scripts |
| Anti-Detect | `/src/anti_detect` | Policy manager, JS templates, validator |
| Database | `/src/db` | Models, migrations, repositories |
| Native Client | `/src/native_client` | NativeShim & OSHelper IPC |
| Storage | `/src/storage` | Exports, user_data_dir management |
| CLI | `/src/cli` | Terminal interface |
| Logging | `/src/logging` | Structured logging, audit events |
| NativeShim | `/native/network-shim` | TLS/DNS proxy service (Rust) |
| OSHelper | `/native/os-helper` | OS-level operations (Go/PowerShell) |

---

## 4.3 Profile Start Flow

```
1. POST /api/v1/profiles/{id}/start
2. Engine checks lock on user_data_dir
3. If locked → return PROFILE_LOCKED (409)
4. If MAC/device spoofing requested:
   a. OSHelper applies changes
   b. Stores rollback info
5. Engine requests NativeShim endpoint allocation
6. NativeShim configures TLS/JA3 + DNS
7. NativeShim returns localhost:PORT proxy
8. Engine acquires lock
9. Engine launches Playwright persistent context:
   - user_data_dir = profile directory
   - proxy = NativeShim endpoint
10. Engine injects anti-detect init scripts
11. Engine records run_instance (status=RUNNING)
12. Return run_id
```

## 4.4 Profile Stop Flow

```
1. POST /api/v1/profiles/{id}/stop
2. Engine stops Playwright context
3. NativeShim releases endpoint
4. OSHelper rolls back OS changes
5. Engine releases lock
6. Engine updates run_instance (status=STOPPED)
7. Return success
```

---

## 4.5 NativeShim Service Model

| Aspect | Value |
|--------|-------|
| Service Name | `SuperBrowserNativeShim` |
| Runtime | Single Windows Service (daemon) |
| Port Range | 10000-10100 (101 ports) |
| Capacity | Up to 101 concurrent profiles |
| Registration | At install time (one-time UAC) |
| Startup | Auto-start (delayed) |

### Endpoint Management
- Engine requests allocation via NativeShim control API
- Each profile gets unique `localhost:PORT`
- Endpoint released on profile stop

---

## 4.6 Engine Service Model

| Aspect | Value |
|--------|-------|
| Service Name | `SuperBrowserEngine` |
| Runtime | Windows Service (daemon) |
| Dependencies | `SuperBrowserNativeShim` |
| API Endpoint | `http://127.0.0.1:8000/api/v1/` |
| Health Check | `GET /api/v1/health` |

### CLI Management
```bash
sb service status      # Check status
sb service start       # Start service
sb service stop        # Stop service
sb service restart     # Restart service
```

---

## 4.7 Security Controls

- NativeShim & OSHelper authenticate via local token
- All IPC uses authenticated channel
- Installer requests UAC once for service registration
- Secrets encrypted via Windows DPAPI (machine scope)

### Firewall Policy
- **Default:** NO automatic changes
- **Opt-in:** `--apply-firewall` flag required
- **Audit:** All changes logged
- **Rollback:** Automatic on stop or uninstall
