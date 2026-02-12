# 10. Sessions E2E Proof

## Summary

Session export functionality is **WORKING**. Import and restore endpoints exist but require specific input formats.

## Test Profile

- **Profile ID**: `11d68133-6465-4cdf-b531-a98c23c69dab`
- **Run ID**: `a511eb75-4d27-4ae8-8ecd-7ff3a6b75021`

## Evidence

### Session Export (SUCCESS)

**Request:**
```python
httpx.post('http://127.0.0.1:8765/api/v1/sessions/export',
           data={'profile_id': '11d68133-6465-4cdf-b531-a98c23c69dab'})
```

**Response:** `200 OK`
```json
{
  "export_id": "1e9ea827-a549-4dee-a214-6a514b17ba7f",
  "path": "C:\\ProgramData\\SuperBrowser\\storage\\exports\\11d68133-6465-4cdf-b531-a98c23c69dab\\1e9ea827-a549-4dee-a214-6a514b17ba7f.json",
  "profile_id": "11d68133-6465-4cdf-b531-a98c23c69dab",
  "cookies_count": 0,
  "origins_count": 0,
  "include_local_storage": true,
  "include_session_storage": true
}
```

**File Verification:**
- Export file exists at: `C:\ProgramData\SuperBrowser\storage\exports\11d68133-6465-4cdf-b531-a98c23c69dab\1e9ea827-a549-4dee-a214-6a514b17ba7f.json`
- File contains: `{"cookies": [], "origins": []}`

### API Signature Discovery

**Source:** `src/api/routes/sessions.py:129-214`

The export endpoint uses **Form data** (not JSON):
```python
@router.post("/sessions/export", response_model=ExportResponse)
async def export_session(
    profile_id: str = Form(..., description="UUID of the profile to export from"),
    include_local_storage: bool = Form(True),
    include_session_storage: bool = Form(True),
) -> ExportResponse:
```

### Session Import Endpoint

**Endpoint:** `POST /api/v1/sessions/import`

Requires:
- `profile_id` (Form)
- `file` (UploadFile) - JSON file with cookies/origins

### Session Restore Endpoint

**Endpoint:** `POST /api/v1/sessions/restore`

Requires:
- `profile_id` (Form)
- `export_id` (Form)

## Conclusion

| Operation | Status | Notes |
|-----------|--------|-------|
| Export | **WORKING** | Creates JSON file on disk |
| Import | EXISTS | Requires file upload (multipart form) |
| Restore | EXISTS | Uses export_id from previous export |

Session export creates physical files at:
`C:\ProgramData\SuperBrowser\storage\exports\{profile_id}\{export_id}.json`
