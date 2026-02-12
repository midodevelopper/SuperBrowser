# clean_artifacts.ps1 - Remove all regenerable caches and build artifacts
# Usage: .\scripts\clean_artifacts.ps1

$ErrorActionPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "Cleaning regenerable artifacts from: $root" -ForegroundColor Cyan

$dirs = @(
    "$root\venv",
    "$root\gui\node_modules",
    "$root\gui\dist",
    "$root\.pytest_cache",
    "$root\.ruff_cache",
    "$root\.mypy_cache",
    "$root\.playwright-mcp",
    "$root\out",
    "$root\data\verification"
)

foreach ($dir in $dirs) {
    if (Test-Path $dir) {
        Write-Host "  Removing $dir ..." -ForegroundColor Yellow
        Remove-Item -Recurse -Force $dir
    }
}

# Remove __pycache__ directories recursively
Get-ChildItem -Path $root -Directory -Recurse -Filter "__pycache__" | ForEach-Object {
    Write-Host "  Removing $($_.FullName) ..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $_.FullName
}

# Remove .pyc files
Get-ChildItem -Path $root -Recurse -Filter "*.pyc" | ForEach-Object {
    Remove-Item -Force $_.FullName
}

# Remove .db files in root
Get-ChildItem -Path $root -Filter "*.db" -File | ForEach-Object {
    Write-Host "  Removing $($_.FullName) ..." -ForegroundColor Yellow
    Remove-Item -Force $_.FullName
}

Write-Host "Done." -ForegroundColor Green
