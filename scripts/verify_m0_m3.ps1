# verify_m0_m3.ps1
# Strict M0->M3 verification script.
# Run from repository root on the Windows dev VM.
# IMPORTANT: if any environment value differs, STOP and ask one short clarifying question.

Param()

# === Configuration (edit only if necessary) ===
$ENGINE_HOST = "http://127.0.0.1"
$ENGINE_PORT = 8000
$API_BASE = "http://127.0.0.1:8000/api/v1"
$DB_PATH = "C:\ProgramData\SuperBrowser\data\superbrowser.sqlite"
$DEV_TOKEN = "local-token-placeholder"
$VER_DIR = ".\data\verification\m0_m3_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
$PYTHON = ".\venv\Scripts\python.exe"

# Create verification directory
New-Item -ItemType Directory -Force -Path $VER_DIR | Out-Null

Write-Output "VERIFICATION START: $(Get-Date -Format s) (UTC: $((Get-Date).ToUniversalTime()))"
Write-Output "API_BASE = $API_BASE"
Write-Output "DB_PATH = $DB_PATH"
Write-Output "VER_DIR = $VER_DIR"

function Save-Output($name, $content) {
    $path = Join-Path $VER_DIR $name
    $content | Out-File -FilePath $path -Encoding utf8
    Write-Output "Saved evidence: $path"
    return $path
}

# === Section A: File integrity (M0, M1, M2, M3 expected files) ===
Write-Output "`n=== A: File integrity ==="
$filesToHash = @(
    # M0 core
    "src/api/main.py",
    "src/api/routes/health.py",
    "src/api/routes/profiles.py",
    "src/cli/sb.py",
    "src/db/migration_runner.py",
    "src/logging/logger.py",
    "requirements.txt",
    "docs/api/openapi.yaml",
    # M1
    "src/api/schemas/profiles.py",
    "src/core/lock_manager.py",
    "src/core/playwright_manager.py",
    # M2
    "src/api/routes/bookmarks.py",
    "src/api/routes/extensions.py",
    "src/db/bookmark_repository.py",
    "src/db/extension_pack_repository.py",
    "src/db/migrations/0012_create_bookmarks.sql",
    "src/db/migrations/0013_create_extension_packs.sql",
    # M3
    "src/anti_detect/seed_manager.py",
    "src/anti_detect/presets.py",
    "src/anti_detect/script_generator.py",
    "src/anti_detect/validator.py",
    "src/api/routes/anti_detect.py",
    "src/static/fingerprint_test.html"
)
$hashes = @{}
foreach ($f in $filesToHash) {
    if (Test-Path $f) {
        $h = (Get-FileHash -Algorithm SHA256 $f).Hash
        $hashes[$f] = $h
        Write-Output "OK $f : $h"
    } else {
        Write-Output "MISSING $f"
        $hashes[$f] = $null
    }
}
Save-Output "A_file_hashes.json" ($hashes | ConvertTo-Json -Depth 3)

# === Section B: DB schema and migrations ===
Write-Output "`n=== B: Database schema and migrations ==="
if (-not (Test-Path $DB_PATH)) {
    Write-Output "ERROR: DB not found at $DB_PATH"
    Save-Output "B_db_error.txt" "DB not found at $DB_PATH"
    throw "DB not found: $DB_PATH"
}

# Use Python for sqlite3 queries (more portable than sqlite3 CLI)
# schema_version
$schema = & $PYTHON -c "import sqlite3; conn=sqlite3.connect(r'$DB_PATH'); print(conn.execute(`"SELECT value FROM settings WHERE key='schema_version'`").fetchone()[0])" 2>&1
Save-Output "B_schema_version.txt" $schema
Write-Output "Schema version: $schema"

# list tables
$tables = & $PYTHON -c "import sqlite3; conn=sqlite3.connect(r'$DB_PATH'); print(' '.join([r[0] for r in conn.execute(`"SELECT name FROM sqlite_master WHERE type='table' ORDER BY name`").fetchall()]))" 2>&1
Save-Output "B_tables.txt" $tables
Write-Output "Tables: $tables"

# verify M3 tables exist
$expectedTables = @("bookmarks","extension_packs","profile_extension_packs","anti_detection_policies")
foreach ($t in $expectedTables) {
    $res = & $PYTHON -c "import sqlite3; conn=sqlite3.connect(r'$DB_PATH'); r=conn.execute(`"SELECT name FROM sqlite_master WHERE type='table' AND name='$t'`").fetchone(); print(r[0] if r else '')" 2>&1
    Write-Output "Table $t present? -> $res"
}

# === Section C: M0-M2 API smoke checks (health, auth, CRUD basics) ===
Write-Output "`n=== C: M0-M2 API smoke checks ==="
$hdrNoToken = @{}
# Health
$health = curl.exe -s -S "$API_BASE/health"
Save-Output "C_health.json" $health
Write-Output "Health: $health"

# Auth missing
$noTokenRes = curl.exe -s -i "$API_BASE/profiles"
Save-Output "C_auth_missing.txt" $noTokenRes
Write-Output "Auth missing response saved."

# Auth valid
$profilesList = curl.exe -s -H "X-Local-Token: $DEV_TOKEN" "$API_BASE/profiles?limit=2"
Save-Output "C_profiles_list.json" $profilesList
Write-Output "Profiles list sample: $(if ($profilesList.Length -gt 200) { $profilesList.Substring(0,200) + '...' } else { $profilesList })"

# === Section D: M3 API - Anti-detection CRUD, presets, validator, test endpoint ===
Write-Output "`n=== D: M3 API verification ==="
# List policies
$policies = curl.exe -s -H "X-Local-Token: $DEV_TOKEN" "$API_BASE/anti-detection/policies"
Save-Output "D_policies_list.json" $policies
Write-Output "Policies: saved"

# Create policy (balanced)
$policyCreate = @"
{
  "name":"verify-m3-policy",
  "enabled": true,
  "seed":"verify-seed-000",
  "techniques":{"canvas":{"enabled":true},"webgl":{"enabled":true},"navigator":{"enabled":true}},
  "aggressiveness":"balanced"
}
"@
$policyCreated = curl.exe -s -X POST -H "Content-Type: application/json" -H "X-Local-Token: $DEV_TOKEN" -d $policyCreate "$API_BASE/anti-detection/policies"
Save-Output "D_policy_created.json" $policyCreated
Write-Output "Policy created: $policyCreated"
$policyId = ($policyCreated | ConvertFrom-Json).id

# Get policy
$policyGet = curl.exe -s -H "X-Local-Token: $DEV_TOKEN" "$API_BASE/anti-detection/policies/$policyId"
Save-Output "D_policy_get.json" $policyGet

# Validate good config
$validConfig = '{ "techniques": {"canvas": {"enabled":true}}, "aggressiveness":"balanced" }'
$validResp = curl.exe -s -X POST -H "Content-Type: application/json" -H "X-Local-Token: $DEV_TOKEN" -d $validConfig "$API_BASE/anti-detection/validate"
Save-Output "D_validate_valid.json" $validResp

# Validate bad config
$invalidConfig = '{ "techniques": {"canvas": {"enabled":true, "noise_level":"invalid"}} }'
$invalidResp = curl.exe -s -X POST -H "Content-Type: application/json" -H "X-Local-Token: $DEV_TOKEN" -d $invalidConfig "$API_BASE/anti-detection/validate"
Save-Output "D_validate_invalid.json" $invalidResp

# Run anti-detection test (non-destructive)
$testBody = "{`"policy_id`":`"$policyId`"}"
$testResp = curl.exe -s -X POST -H "Content-Type: application/json" -H "X-Local-Token: $DEV_TOKEN" -d $testBody "$API_BASE/anti-detection/test"
Save-Output "D_test_response.json" $testResp

# === Section E: JS templates content checks ===
Write-Output "`n=== E: JS Template content checks ==="
$templates = @(
    "src/anti_detect/templates/canvas.js",
    "src/anti_detect/templates/webgl.js",
    "src/anti_detect/templates/audio.js",
    "src/anti_detect/templates/navigator.js",
    "src/anti_detect/templates/clientrects.js",
    "src/anti_detect/templates/fonts.js",
    "src/anti_detect/templates/media.js",
    "src/anti_detect/templates/webrtc.js"
)
$patternMap = @{
    "canvas.js" = @("toDataURL","getImageData","noise")
    "webgl.js"  = @("getParameter","UNMASKED_VENDOR_WEBGL","UNMASKED_RENDERER_WEBGL")
    "audio.js"  = @("AudioContext","AnalyserNode","getFloatFrequencyData")
    "navigator.js" = @("platform","hardwareConcurrency","userAgent")
    "clientrects.js" = @("getBoundingClientRect","getClientRects")
    "fonts.js" = @("measureText","font")
    "media.js" = @("enumerateDevices","deviceId")
    "webrtc.js" = @("RTCPeerConnection","candidate")
}
$tplReport = @{}
foreach ($t in $templates) {
    $exists = Test-Path $t
    $tplReport[$t] = @{found=$exists; patterns=@{}}
    if ($exists) {
        $content = Get-Content $t -Raw
        foreach ($p in $patternMap[(Split-Path $t -Leaf)]) {
            $ok = $false
            if ($content -match $p) { $ok = $true }
            $tplReport[$t].patterns[$p] = $ok
            Write-Output "$t -> pattern '$p' : $ok"
        }
    } else {
        Write-Output "MISSING template $t"
    }
}
Save-Output "E_templates_report.json" ($tplReport | ConvertTo-Json -Depth 5)

# === Section F: Fingerprint test page accessibility ===
Write-Output "`n=== F: Fingerprint test page ==="
$pageUrl = "${ENGINE_HOST}:${ENGINE_PORT}/static/fingerprint_test.html"
$status = curl.exe -s -o NUL -w "%{http_code}" $pageUrl
Write-Output "GET $pageUrl -> HTTP $status"
if ($status -eq "200") {
    $pagePreview = curl.exe -s $pageUrl | Select-Object -First 50
    Save-Output "F_page_preview.html" $pagePreview
} else {
    Save-Output "F_page_preview.html" "HTTP $status (not accessible)"
}

# === Section G: Logs & injection evidence ===
Write-Output "`n=== G: Logs & injection evidence ==="
$logFile = "C:\ProgramData\SuperBrowser\logs\engine.log"
if (Test-Path $logFile) {
    $recent = Get-Content $logFile -Tail 200
    Save-Output "G_engine_recent.log" $recent
    # grep for injection keywords
    $inj = $recent | Select-String -Pattern "inject|anti-detect|add_init_script|anti-detection|seed" -CaseSensitive:$false
    Save-Output "G_injection_matches.log" $inj
    Write-Output "Injection matches saved"
} else {
    Write-Output "Log file not found: $logFile"
    Save-Output "G_engine_recent.log" "MISSING"
}

# === Section H: Pytest results capture ===
Write-Output "`n=== H: Pytest run ==="
$pytestLog = Join-Path $VER_DIR "pytest_m3_full.log"
$pytestTail = Join-Path $VER_DIR "pytest_m3_tail.log"
pytest -v --tb=short 2>&1 | Tee-Object -FilePath $pytestLog
Get-Content $pytestLog -Tail 40 | Tee-Object -FilePath $pytestTail
Write-Output "Saved pytest log to pytest_m3_full.log"

# === Section I: Final JSON summary ===
Write-Output "`n=== I: Build summary JSON ==="
$schemaVersion = & $PYTHON -c "import sqlite3; conn=sqlite3.connect(r'$DB_PATH'); print(conn.execute(`"SELECT value FROM settings WHERE key='schema_version'`").fetchone()[0])" 2>&1
$policyCreatedContent = ""
$testRespContent = ""
$pytestTailContent = ""

if (Test-Path (Join-Path $VER_DIR "D_policy_created.json")) {
    $policyCreatedContent = Get-Content -Raw (Join-Path $VER_DIR "D_policy_created.json")
}
if (Test-Path (Join-Path $VER_DIR "D_test_response.json")) {
    $testRespContent = Get-Content -Raw (Join-Path $VER_DIR "D_test_response.json")
}
if (Test-Path $pytestTail) {
    $pytestTailContent = Get-Content -Raw $pytestTail
}

$summary = @{
    verification_timestamp_utc = (Get-Date).ToUniversalTime().ToString("s") + "Z"
    spec_version = "1.1.0"
    milestones_verified = @("M0","M1","M2","M3")
    overall_result = "UNKNOWN"
    file_integrity = $hashes
    db_schema = $schemaVersion
    templates_report = $tplReport
    policy_create = $policyCreatedContent
    policy_test = $testRespContent
    pytest_tail = $pytestTailContent
}
$summaryJson = $summary | ConvertTo-Json -Depth 6
Save-Output "I_summary.json" $summaryJson
Write-Output "Verification artifacts saved under $VER_DIR"
Write-Output "VERIFICATION COMPLETE: $(Get-Date -Format s)"
