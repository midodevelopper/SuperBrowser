# Quick Start Guide

This guide will help you create your first browser profile and start browsing.

---

## Prerequisites

- Super Browser installed and running
- API token configured (`SB_DEV_TOKEN` environment variable)

---

## Step 1: Verify Engine is Running

```powershell
curl http://127.0.0.1:8000/api/v1/health
```

Expected: `{"status": "healthy"}`

---

## Step 2: Create Your First Profile

```powershell
$headers = @{
    "X-Local-Token" = $env:SB_DEV_TOKEN
    "Content-Type" = "application/json"
}

$body = @{
    name = "My First Profile"
    group_name = "default"
    tags = @("test")
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles" `
    -Method POST `
    -Headers $headers `
    -Body $body
```

Response:
```json
{
  "id": "abc123-...",
  "name": "My First Profile",
  "status": "STOPPED",
  ...
}
```

Save the `id` for the next step.

---

## Step 3: Start the Profile

```powershell
$profileId = "abc123-..."  # Use your profile ID

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles/$profileId/start" `
    -Method POST `
    -Headers $headers `
    -Body '{"headless": false}'
```

A browser window will open.

---

## Step 4: Check Profile Status

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles/$profileId/status" `
    -Headers $headers
```

Response shows `"status": "RUNNING"` while browser is open.

---

## Step 5: Stop the Profile

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles/$profileId/stop" `
    -Method POST `
    -Headers $headers
```

Browser window closes and session data is saved.

---

## Step 6: List All Profiles

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles" `
    -Headers $headers
```

---

## Next Steps

- **Add anti-detection:** See [Anti-Detection Guide](anti-detection.md)
- **Manage cookies:** Export and import session cookies
- **Create profile groups:** Organize profiles by purpose
- **Use presets:** Apply QA, Balanced, or Aggressive fingerprint settings

---

## Common Operations

### Delete a Profile

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles/$profileId" `
    -Method DELETE `
    -Headers $headers
```

### Clone a Profile

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles/$profileId/clone" `
    -Method POST `
    -Headers $headers `
    -Body '{"new_name": "Cloned Profile"}'
```

### Export Session

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/sessions/export" `
    -Method POST `
    -Headers $headers `
    -Body "{`"profile_id`": `"$profileId`"}"
```

---

## API Documentation

Full API documentation is available at:
- Swagger UI: http://127.0.0.1:8000/api/v1/docs
- OpenAPI JSON: http://127.0.0.1:8000/api/v1/openapi.json

---

## Advanced Features Quick Start

This section walks through implementing advanced anti-detection features using Claude Code.

### Step 1: Analyze Existing Code Patterns

Before implementing, familiarize yourself with the existing codebase patterns:

1. `src/anti_detect/templates/navigator.js` - JavaScript template pattern (IIFE with `window.__sb_config`)
2. `src/anti_detect/script_generator.py` - How templates are loaded and combined
3. `src/anti_detect/validator.py` - Validation patterns
4. `src/api/routes/anti_detect.py` - API route patterns
5. `gui/src/pages/ProfileDetailPage.tsx` - UI patterns

### Step 2: Implementation Order

1. **Database Migration** - Create `src/db/migrations/0022_add_advanced_features.sql` with tables for TLS presets, client hints presets, WebGPU presets, speech voices, media codecs, real fingerprints, cookie robot, and synchronizer sessions.
2. **Pydantic Schemas** - Create `src/api/schemas/advanced_features.py` with models for all 38+ features.
3. **JavaScript Templates** - Create injection templates in `src/anti_detect/templates/` (client_hints, automation, webgpu, port_scan_protection, battery, sensors, etc.)
4. **Backend Integration** - Update `script_generator.py`, `validator.py`, and add preset API endpoints.
5. **Frontend Components** - Create `gui/src/components/advanced/AdvancedSettingsPanel.tsx` and add an "Advanced" tab.

### Step 3: Validation

After each phase, validate:

```bash
# Test migration
python -c "from src.db.migration_runner import run_migrations; run_migrations()"

# Test schemas
python -c "from src.api.schemas.advanced_features import AdvancedFeaturesConfig; print(AdvancedFeaturesConfig().model_dump_json(indent=2))"

# Run existing tests
pytest tests/test_anti_detect.py -v
```

### Step 4: Testing Platforms

Test each feature against:
- https://browserleaks.com (all tests)
- https://bot.sannysoft.com (automation detection)
- https://abrahamjuliot.github.io/creepjs/ (comprehensive)
- https://pixelscan.net (fingerprint)

For full details, see [Advanced Features](advanced-features.md) and the [Anti-Detection Spec](../spec/anti-detect.md).

