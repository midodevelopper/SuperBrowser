# GUI Readiness for Tauri

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Read-Only Audit

## 1. Current GUI Status

| Path | Exists |
|------|--------|
| `gui/` | NO |
| `desktop/` | NO |
| `src-tauri/` | NO |
| `tauri.conf.json` | NO |
| `package.json` | NO |
| `electron/` | NO |

**Conclusion:** No GUI framework artifacts exist. Project is backend/CLI only.

## 2. Backend API for GUI Integration

```
Base URL: http://127.0.0.1:8000/api/v1
Authentication: X-Local-Token header
OpenAPI Docs: /api/v1/docs
```

### Key Endpoints for GUI

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Check backend status |
| `/profiles` | GET/POST | Manage profiles |
| `/profiles/{id}/start` | POST | Launch browser |
| `/profiles/{id}/stop` | POST | Stop browser |
| `/profiles/{id}/status` | GET | Check state |
| `/anti-detection/presets` | GET | Get presets |

### WebSocket Endpoint
```
ws://127.0.0.1:8000/api/v1/profiles/{id}/cookies/collect
```

## 3. Recommended Tauri Architecture

```
┌─────────────────┐     HTTP     ┌─────────────────┐
│   Tauri App     │◄────────────►│  FastAPI        │
│  (Rust + Web)   │  localhost   │  Backend        │
└─────────────────┘              └─────────────────┘
```

### Proposed Directory Structure
```
super-browser/
├── src/                    # Python backend (existing)
├── src-tauri/              # Tauri Rust backend (new)
│   ├── Cargo.toml
│   ├── tauri.conf.json
│   └── src/main.rs
├── gui/                    # Web frontend (new)
│   ├── package.json
│   ├── src/
│   │   ├── App.tsx
│   │   └── api/client.ts
│   └── vite.config.ts
└── ...
```

## 4. Framework Options

| Framework | Recommendation |
|-----------|----------------|
| React | Good (ecosystem) |
| Vue | Good (simplicity) |
| Svelte | Good (performance) |

## Conclusions

1. **No GUI currently exists** - clean slate
2. **No Electron artifacts** - no migration needed
3. **Backend API is GUI-ready**
4. **Recommended:** HTTP communication over localhost
5. **Tauri sidecar** can bundle PyInstaller executable
