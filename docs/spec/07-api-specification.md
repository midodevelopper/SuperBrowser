# 7. API Specification

## 7.1 Overview

| Aspect | Value |
|--------|-------|
| Framework | FastAPI |
| Base URL | `http://127.0.0.1:8000/api/v1` |
| OpenAPI | `/api/v1/openapi.json` |
| Swagger UI | `/api/v1/docs` |
| Authentication | `X-Local-Token` header |

---

## 7.2 Core Endpoints

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Basic health check |
| GET | `/health/detailed` | Component status |

### Profiles

| Method | Path | Description |
|--------|------|-------------|
| GET | `/profiles` | List profiles (paginated) |
| POST | `/profiles` | Create profile |
| GET | `/profiles/{id}` | Get profile |
| PUT | `/profiles/{id}` | Update profile |
| DELETE | `/profiles/{id}` | Delete profile |
| POST | `/profiles/{id}/start` | Start browser session |
| POST | `/profiles/{id}/stop` | Stop browser session |
| GET | `/profiles/{id}/status` | Get run status |
| POST | `/profiles/{id}/clone` | Clone profile |
| POST | `/profiles/bulk` | Bulk create (JSON) |
| POST | `/profiles/bulk/csv` | Bulk create (CSV) |

### Sessions

| Method | Path | Description |
|--------|------|-------------|
| POST | `/sessions/export` | Export storage state |
| POST | `/sessions/import` | Import storage state |
| POST | `/sessions/restore` | Restore and start session |
| GET | `/profiles/{id}/cookies` | Get cookies |
| POST | `/profiles/{id}/cookies/import` | Import cookies |
| POST | `/profiles/{id}/cookies/export` | Export cookies |
| WS | `/profiles/{id}/cookies/collect` | Real-time cookie stream |

### Bookmarks

| Method | Path | Description |
|--------|------|-------------|
| GET | `/profiles/{id}/bookmarks` | List bookmarks |
| POST | `/profiles/{id}/bookmarks` | Create bookmark |
| GET | `/profiles/{id}/bookmarks/{bid}` | Get bookmark |
| PUT | `/profiles/{id}/bookmarks/{bid}` | Update bookmark |
| DELETE | `/profiles/{id}/bookmarks/{bid}` | Delete bookmark |
| POST | `/profiles/{id}/bookmarks/bulk` | Bulk create |
| GET | `/profiles/{id}/bookmarks/folders` | List folders |

### Extensions

| Method | Path | Description |
|--------|------|-------------|
| GET | `/extension-packs` | List extension packs |
| POST | `/extension-packs` | Create pack |
| GET | `/extension-packs/{id}` | Get pack |
| PUT | `/extension-packs/{id}` | Update pack |
| DELETE | `/extension-packs/{id}` | Delete pack |
| POST | `/profiles/{id}/extension-packs/{pid}` | Attach pack |
| DELETE | `/profiles/{id}/extension-packs/{pid}` | Detach pack |

### Anti-Detection

| Method | Path | Description |
|--------|------|-------------|
| GET | `/anti-detection/policies` | List policies |
| POST | `/anti-detection/policies` | Create policy |
| GET | `/anti-detection/policies/{id}` | Get policy |
| PUT | `/anti-detection/policies/{id}` | Update policy |
| DELETE | `/anti-detection/policies/{id}` | Delete policy |
| POST | `/anti-detection/test` | Test configuration |
| POST | `/anti-detection/validate` | Validate config |
| GET | `/anti-detection/presets` | List presets |
| GET | `/anti-detection/presets/{name}` | Get preset config |
| POST | `/anti-detection/generate-script` | Generate JS code |

### Logs

| Method | Path | Description |
|--------|------|-------------|
| GET | `/logs` | Query engine logs |
| GET | `/audit` | Query audit events |

---

## 7.3 Pagination

All list endpoints use `limit/offset` pagination:

```
GET /api/v1/profiles?limit=20&offset=0
```

Response format:
```json
{
  "items": [...],
  "total": 100,
  "limit": 20,
  "offset": 0,
  "has_more": true
}
```

---

## 7.4 Error Envelope

All errors follow this format:

```json
{
  "code": "ERROR_CODE",
  "message": "Human-readable message",
  "details": {}
}
```

### Common Error Codes

| Code | HTTP | Description |
|------|------|-------------|
| `PROFILE_NOT_FOUND` | 404 | Profile does not exist |
| `PROFILE_LOCKED` | 409 | Profile is running |
| `VALIDATION_ERROR` | 422 | Invalid request data |
| `UNAUTHORIZED` | 401 | Missing/invalid token |
| `INTERNAL_ERROR` | 500 | Server error |

---

## 7.5 Authentication

All endpoints (except `/health`) require:

```
X-Local-Token: <token>
```

Token configured via `SB_DEV_TOKEN` environment variable.

---

## 7.6 WebSocket Events

Cookie collector stream (`/profiles/{id}/cookies/collect`):

```json
{
  "event": "cookie_added",
  "data": {
    "name": "session_id",
    "value": "abc123",
    "domain": ".example.com",
    "path": "/",
    "expires": 1735689600
  }
}
```

---

*Full OpenAPI specification: [openapi.yaml](../api/openapi.yaml)*
