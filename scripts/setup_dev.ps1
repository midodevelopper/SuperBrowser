# setup_dev.ps1 - Set up development environment for Super Browser
# Usage: .\scripts\setup_dev.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "=== Super Browser Development Setup ===" -ForegroundColor Cyan
Write-Host "Project root: $root" -ForegroundColor Gray

# Step 1: Python virtual environment
Write-Host "`n[1/5] Creating Python virtual environment..." -ForegroundColor Yellow
if (-not (Test-Path "$root\venv")) {
    python -m venv "$root\venv"
    Write-Host "  Created venv/" -ForegroundColor Green
} else {
    Write-Host "  venv/ already exists, skipping" -ForegroundColor Gray
}

# Step 2: Install Python dependencies
Write-Host "`n[2/5] Installing Python dependencies..." -ForegroundColor Yellow
& "$root\venv\Scripts\pip" install -e "$root[dev,windows]" --quiet
Write-Host "  Python dependencies installed" -ForegroundColor Green

# Step 3: Install Playwright browsers
Write-Host "`n[3/5] Installing Playwright browsers..." -ForegroundColor Yellow
& "$root\venv\Scripts\python" -m playwright install chromium
Write-Host "  Playwright chromium installed" -ForegroundColor Green

# Step 4: Install GUI dependencies
Write-Host "`n[4/5] Installing GUI dependencies..." -ForegroundColor Yellow
Push-Location "$root\gui"
npm install --silent
Pop-Location
Write-Host "  GUI dependencies installed" -ForegroundColor Green

# Step 5: Run database migrations
Write-Host "`n[5/5] Running database migrations..." -ForegroundColor Yellow
& "$root\venv\Scripts\python" -c "from src.db.migration_runner import run_migrations; import asyncio; asyncio.run(run_migrations())" 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "  Migrations applied" -ForegroundColor Green
} else {
    Write-Host "  Migration runner not available (run server to auto-migrate)" -ForegroundColor Gray
}

# Health check
Write-Host "`n=== Setup Complete ===" -ForegroundColor Cyan
Write-Host "To start the backend:  .\venv\Scripts\python -m uvicorn src.api.main:app --reload" -ForegroundColor White
Write-Host "To start the GUI:      cd gui && npm run dev" -ForegroundColor White
Write-Host "To run tests:          .\venv\Scripts\pytest tests/" -ForegroundColor White
