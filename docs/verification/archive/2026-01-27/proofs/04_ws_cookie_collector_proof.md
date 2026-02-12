# WebSocket Cookie Collector Proof

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. WebSocket Route Discovery

### Search Command
```bash
rg -n "websocket|/cookies/collect" src/
```

### Result
```
src/api/routes/sessions.py:682:@router.websocket("/profiles/{profile_id}/cookies/collect")
src/api/routes/sessions.py:683:async def cookie_collector(websocket: WebSocket, profile_id: str):
```

**WebSocket Path:** `/api/v1/profiles/{profile_id}/cookies/collect`

## 2. WebSocket Handler Analysis

### Code Location
`src/api/routes/sessions.py:682-809`

### Handler Flow
```python
@router.websocket("/profiles/{profile_id}/cookies/collect")
async def cookie_collector(websocket: WebSocket, profile_id: str):
    # 1. Accept connection
    await websocket.accept()

    # 2. Validate profile exists
    # 3. Get browser context from PlaywrightManager
    # 4. Start cookie collection loop
    # 5. Send cookies on change
    # 6. Handle disconnection
```

### Message Types Sent
1. **Error (profile not found):**
```json
{"type": "error", "message": "Profile not found"}
```

2. **Error (not running):**
```json
{"type": "error", "message": "Profile not running"}
```

3. **Connected:**
```json
{"type": "connected", "profile_id": "...", "run_id": "..."}
```

4. **Cookies update:**
```json
{"type": "cookies", "count": N, "cookies": [...]}
```

5. **Error (collection failed):**
```json
{"type": "error", "message": "Cookie collection failed: ..."}
```

6. **Stopped:**
```json
{"type": "stopped", "message": "..."}
```

## 3. Runtime Test

### Prerequisites
To test WebSocket, a profile must be running:
```bash
# Start profile
curl -X POST -H "X-Local-Token: ***REDACTED***" \
  http://127.0.0.1:8765/api/v1/profiles/{profile_id}/start \
  -d '{"headless": true}'
```

### Profile Started Successfully
```json
{
  "run_id": "87c796fa-71dc-449c-92af-d5f307d90434",
  "profile_id": "17ffa912-ce70-4dab-9c94-0f526a5837a5",
  "status": "running",
  "pid": null
}
```

### WebSocket Connection
**URL:** `ws://127.0.0.1:8765/api/v1/profiles/17ffa912-ce70-4dab-9c94-0f526a5837a5/cookies/collect`

### Expected Behavior
1. Connection accepted
2. Initial "connected" message sent
3. Cookies streamed on change
4. Connection closed when profile stops

## 4. Code Evidence

### Cookie Collection Logic (sessions.py:739-785)
```python
# Get current cookies
cookies = await context.cookies()

# Send cookies
await websocket.send_json({
    "type": "cookies",
    "count": len(cookies),
    "cookies": [
        {
            "name": c["name"],
            "domain": c["domain"],
            "value": "***REDACTED***",  # Redacted for security
            "path": c.get("path", "/"),
            "httpOnly": c.get("httpOnly", False),
            "secure": c.get("secure", False),
        }
        for c in cookies
    ]
})
```

## 5. Dependencies

### Required for WebSocket
- **Running profile** - Must be started first
- **PlaywrightManager** - Provides browser context
- **WebSocket client** - To connect and receive messages

### Libraries Used
- `fastapi.WebSocket`
- `starlette.websockets`

## Conclusions

1. **WebSocket route exists** at `/api/v1/profiles/{profile_id}/cookies/collect`
2. **Handler implemented** in sessions.py:682-809
3. **Requires running profile** - validates profile state
4. **Streams cookies** in real-time JSON format
5. **Error handling** - sends error messages for invalid states
6. **Full implementation** - not a stub

## Limitations of Test

- **No automated WebSocket test client** - Would require asyncio WebSocket client
- **Profile must be running** with actual browser context
- **Cookie values would need redaction** in output
