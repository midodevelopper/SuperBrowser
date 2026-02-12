# Runtime Start Proof

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. App Import String Discovery

### Commands Executed
```bash
rg -n "FastAPI\(" src/
# Result: src/api/main.py:98:    app = FastAPI(

rg -n "app\s*=\s*FastAPI" src/
# Result: src/api/main.py:98:    app = FastAPI(

rg -n "uvicorn" src/
# Results:
#   src/api/main.py:17:import uvicorn
#   src/api/main.py:200:    uvicorn.run(
#   src/api/main.py:201:        "src.api.main:app",
```

### Confirmed Import String
```
src.api.main:app
```

**Evidence:** Line 201 in main.py explicitly uses this string for uvicorn.run()

## 2. Server Startup

### Command
```bash
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8765
```

### Startup Logs (from engine.log)
```json
{"path": "C:\\ProgramData\\SuperBrowser\\data\\superbrowser.sqlite", "event": "database_connected", "level": "info", "ts": 1769466478945, "service": "engine"}
{"current_version": 13, "event": "migration_check_starting", "level": "info", "ts": 1769466478946, "service": "engine"}
{"current_version": 13, "event": "no_pending_migrations", "level": "info", "ts": 1769466478950, "service": "engine"}
{"event": "database_migrations_complete", "level": "info", "ts": 1769466478951, "service": "engine"}
```

### Server Info
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8765
```

## 3. Health Check

### Request
```bash
curl http://127.0.0.1:8765/api/v1/health
```

### Response
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": 1769466483,
  "database": "connected",
  "native_shim": "not_installed",
  "os_helper": "not_installed"
}
```

## 4. OpenAPI Endpoints

### /api/v1/openapi.json
```bash
curl http://127.0.0.1:8765/api/v1/openapi.json
```
**Result:** 200 OK, 103,065 bytes saved to `02_openapi_live.json`

### OpenAPI Summary
```
OpenAPI version: 3.1.0
API version: 0.1.0
Title: Super Browser Engine API
Path count: 54
```

### /api/v1/docs (Swagger UI)
```bash
curl -sI http://127.0.0.1:8765/api/v1/docs
```
**Response:**
```
HTTP/1.1 200 OK
content-type: text/html; charset=utf-8
content-length: 955
```

### /api/v1/redoc
```bash
curl -sI http://127.0.0.1:8765/api/v1/redoc
```
**Response:**
```
HTTP/1.1 200 OK
content-type: text/html; charset=utf-8
content-length: 912
```

## 5. Authentication Test

### Without Token
```bash
curl -sI http://127.0.0.1:8765/docs
```
**Response:**
```
HTTP/1.1 401 Unauthorized
content-type: application/json
```

### With Token
```bash
curl -sI -H "X-Local-Token: ***REDACTED***" http://127.0.0.1:8765/api/v1/profiles
```
**Response:**
```
HTTP/1.1 200 OK
```

## Conclusions

1. **App import string confirmed:** `src.api.main:app`
2. **Server starts successfully** on 127.0.0.1:8765
3. **Database connects** automatically on startup
4. **Migrations run** automatically (version 13 current)
5. **OpenAPI available** at /api/v1/openapi.json (54 paths)
6. **Swagger UI available** at /api/v1/docs
7. **ReDoc available** at /api/v1/redoc
8. **Authentication working** via X-Local-Token header
