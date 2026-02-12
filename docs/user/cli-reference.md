# CLI Reference

> **Note:** CLI commands interact with the Engine API. The Engine must be running.

---

## Environment Setup

Set the API token before using CLI commands:

```powershell
$env:SB_DEV_TOKEN = "your-token"
```

---

## Using curl/PowerShell

Since Super Browser is API-first, you can use any HTTP client. Examples below use PowerShell.

### Common Headers

```powershell
$headers = @{
    "X-Local-Token" = $env:SB_DEV_TOKEN
    "Content-Type" = "application/json"
}
$base = "http://127.0.0.1:8000/api/v1"
```

---

## Profile Commands

### List Profiles

```powershell
Invoke-RestMethod -Uri "$base/profiles" -Headers $headers
```

With pagination:
```powershell
Invoke-RestMethod -Uri "$base/profiles?limit=10&offset=0" -Headers $headers
```

### Create Profile

```powershell
$body = @{
    name = "Profile Name"
    group_name = "group"
    tags = @("tag1", "tag2")
} | ConvertTo-Json

Invoke-RestMethod -Uri "$base/profiles" -Method POST -Headers $headers -Body $body
```

### Get Profile

```powershell
Invoke-RestMethod -Uri "$base/profiles/{id}" -Headers $headers
```

### Update Profile

```powershell
$body = @{ name = "New Name" } | ConvertTo-Json
Invoke-RestMethod -Uri "$base/profiles/{id}" -Method PUT -Headers $headers -Body $body
```

### Delete Profile

```powershell
Invoke-RestMethod -Uri "$base/profiles/{id}" -Method DELETE -Headers $headers
```

### Start Profile

```powershell
$body = @{ headless = $false } | ConvertTo-Json
Invoke-RestMethod -Uri "$base/profiles/{id}/start" -Method POST -Headers $headers -Body $body
```

### Stop Profile

```powershell
Invoke-RestMethod -Uri "$base/profiles/{id}/stop" -Method POST -Headers $headers
```

### Get Profile Status

```powershell
Invoke-RestMethod -Uri "$base/profiles/{id}/status" -Headers $headers
```

### Clone Profile

```powershell
$body = @{ new_name = "Cloned Profile" } | ConvertTo-Json
Invoke-RestMethod -Uri "$base/profiles/{id}/clone" -Method POST -Headers $headers -Body $body
```

---

## Session Commands

### Export Storage State

```powershell
$body = @{ profile_id = "profile-id" } | ConvertTo-Json
Invoke-RestMethod -Uri "$base/sessions/export" -Method POST -Headers $headers -Body $body
```

### Import Storage State

```powershell
$body = @{
    profile_id = "profile-id"
    storage_state = @{ cookies = @(); origins = @() }
} | ConvertTo-Json
Invoke-RestMethod -Uri "$base/sessions/import" -Method POST -Headers $headers -Body $body
```

---

## Cookie Commands

### Get Cookies

```powershell
Invoke-RestMethod -Uri "$base/profiles/{id}/cookies" -Headers $headers
```

### Import Cookies

```powershell
$body = @{
    cookies = @(
        @{ name = "session"; value = "abc"; domain = ".example.com" }
    )
} | ConvertTo-Json
Invoke-RestMethod -Uri "$base/profiles/{id}/cookies/import" -Method POST -Headers $headers -Body $body
```

### Export Cookies

```powershell
Invoke-RestMethod -Uri "$base/profiles/{id}/cookies/export" -Method POST -Headers $headers
```

---

## Anti-Detection Commands

### List Policies

```powershell
Invoke-RestMethod -Uri "$base/anti-detection/policies" -Headers $headers
```

### Create Policy

```powershell
$body = @{
    name = "Custom Policy"
    techniques = @{
        canvas = @{ enabled = $true; noise_level = 0.01 }
        webgl = @{ enabled = $true }
    }
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "$base/anti-detection/policies" -Method POST -Headers $headers -Body $body
```

### List Presets

```powershell
Invoke-RestMethod -Uri "$base/anti-detection/presets" -Headers $headers
```

### Get Preset Configuration

```powershell
Invoke-RestMethod -Uri "$base/anti-detection/presets/balanced" -Headers $headers
```

### Validate Configuration

```powershell
$body = @{ techniques = @{ canvas = @{ enabled = $true } } } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri "$base/anti-detection/validate" -Method POST -Headers $headers -Body $body
```

---

## Bulk Operations

### Bulk Create (JSON)

```powershell
$body = @{
    profiles = @(
        @{ name = "Profile 1"; group_name = "bulk" }
        @{ name = "Profile 2"; group_name = "bulk" }
    )
} | ConvertTo-Json -Depth 3

Invoke-RestMethod -Uri "$base/profiles/bulk" -Method POST -Headers $headers -Body $body
```

### Bulk Create (CSV)

```powershell
# Upload CSV file
$csv = Get-Content -Path "profiles.csv" -Raw
Invoke-RestMethod -Uri "$base/profiles/bulk/csv" `
    -Method POST `
    -Headers @{ "X-Local-Token" = $env:SB_DEV_TOKEN; "Content-Type" = "text/csv" } `
    -Body $csv
```

---

## Health Check

```powershell
# Basic health
Invoke-RestMethod -Uri "$base/health"

# Detailed health
Invoke-RestMethod -Uri "$base/health/detailed"
```

---

## Response Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 202 | Accepted (async operation started) |
| 400 | Bad request |
| 401 | Unauthorized |
| 404 | Not found |
| 409 | Conflict (e.g., profile locked) |
| 422 | Validation error |
| 500 | Server error |

