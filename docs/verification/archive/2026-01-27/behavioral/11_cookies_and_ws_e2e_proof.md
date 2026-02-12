# 11. Cookies and WebSocket E2E Proof

## Summary

Cookie GET/Export endpoints are **WORKING**. Import requires file upload. WebSocket endpoint exists but requires running browser context.

## Evidence

### Cookies GET (SUCCESS)

**Request:**
```python
httpx.get('http://127.0.0.1:8765/api/v1/profiles/11d68133-6465-4cdf-b531-a98c23c69dab/cookies')
```

**Response:** `200 OK`
```json
{
  "items": [],
  "total": 0,
  "limit": 100,
  "offset": 0,
  "has_more": false
}
```

### Cookies Export (SUCCESS)

**Request:**
```python
httpx.post('http://127.0.0.1:8765/api/v1/cookies/export',
           data={'profile_id': '11d68133-6465-4cdf-b531-a98c23c69dab'})
```

**Response:** `200 OK`
```json
{
  "export_id": "<uuid>",
  "path": "C:\\ProgramData\\SuperBrowser\\storage\\cookies\\...",
  "profile_id": "11d68133-6465-4cdf-b531-a98c23c69dab",
  "cookies_count": 0
}
```

### Cookies Import

**Endpoint:** `POST /api/v1/cookies/import`

**Requires:** File upload (multipart form)
```
profile_id: Form field
file: UploadFile (JSON or Netscape format)
```

**Error when sending JSON body:**
```json
{
  "detail": [{"type": "missing", "loc": ["body", "file"], "msg": "Field required"}]
}
```

### WebSocket Cookie Collector

**Endpoint:** `ws://127.0.0.1:8765/api/v1/profiles/{profile_id}/cookies/collect`

**Source:** `src/api/routes/cookies.py`

The WebSocket endpoint:
1. Opens a connection
2. Subscribes to browser cookie changes via CDP (Chrome DevTools Protocol)
3. Streams new cookies in real-time to connected clients

**Note:** Requires an active browser context (profile must be running with visible browser).

### Cookie Storage Paths

Export files stored at:
```
C:\ProgramData\SuperBrowser\storage\cookies\{profile_id}\{export_id}.json
```

## Conclusion

| Operation | Status | Notes |
|-----------|--------|-------|
| GET /profiles/{id}/cookies | **WORKING** | Returns cookie list |
| POST /cookies/export | **WORKING** | Creates JSON file on disk |
| POST /cookies/import | EXISTS | Requires file upload |
| WS /cookies/collect | EXISTS | Streams via CDP, needs browser context |

Cookie management is functional for basic operations.
