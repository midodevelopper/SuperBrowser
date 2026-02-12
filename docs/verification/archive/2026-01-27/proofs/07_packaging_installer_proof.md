# Packaging and Installer Proof

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Evidence Collector

## 1. Packaging Files Discovery

### Files Found
```
packaging/
├── superbrowser.spec     # PyInstaller spec
├── build.py              # Build automation script
├── installer.iss         # Inno Setup script
├── version_info.txt      # Windows version resource
└── README.md             # Build documentation
```

## 2. PyInstaller Spec Analysis

### File: `packaging/superbrowser.spec`

**Key Configuration:**
- Entry point: `src/api/main.py`
- Mode: `onedir` (directory-based distribution)
- Bundled data: `static/`, `db/migrations/`
- Console: True (service mode)
- Name: `superbrowser`

### Build Command
```bash
pyinstaller packaging/superbrowser.spec
# Output: dist/superbrowser/
```

## 3. Inno Setup Script Analysis

### File: `packaging/installer.iss`

**Key Configuration:**
```ini
AppName=Super Browser
AppVersion=0.1.0
DefaultDirName={pf}\SuperBrowser
MinVersion=10.0
PrivilegesRequired=admin
```

**Installation Directories:**
```
{pf}\SuperBrowser\              - Application files
{commonappdata}\SuperBrowser\   - Data/Logs
```

**Services Registered:**
- SuperBrowserNativeShim (auto start)
- SuperBrowserEngine (delayed start)

### Build Command
```bash
iscc packaging/installer.iss
# Output: dist/SuperBrowser-Setup.exe
```

## 4. GitHub Actions CI

### Workflows Found
```
.github/workflows/
├── ci.yml                # Main CI pipeline
└── e2e-privileged.yml    # E2E tests (self-hosted)
```

### ci.yml Pipeline
```yaml
on: [push, pull_request] to main

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - Checkout
      - Setup Python 3.11
      - Install dependencies
      - Lint with ruff (continue-on-error)
      - Type check with mypy (continue-on-error)
      - Run unit tests
      - Run integration tests

  build:
    needs: lint-and-test
    steps:
      - Build package (python -m build)
      - Upload artifacts
```

### e2e-privileged.yml
```yaml
runs-on: [self-hosted, windows, x64, lab-vm]
# For E2E tests requiring Windows + admin privileges
```

## 5. Build Automation Script

### File: `packaging/build.py`

**Purpose:** Automates the build process
- Runs PyInstaller
- Handles version embedding
- Prepares distribution

## 6. Dry Run Feasibility

### PyInstaller Dry Run
```bash
# Check if pyinstaller is available
pip show pyinstaller
# Version: 6.18.0

# Dry run not directly supported
# Would need to run: pyinstaller --noconfirm packaging/superbrowser.spec
```

**NOT EXECUTED** - Would create actual dist/ folder and take significant time

### Inno Setup Dry Run
```bash
# Requires Windows + Inno Setup installed
iscc packaging/installer.iss
```

**NOT EXECUTED** - Not a safe dry run, would create installer

## 7. Missing CI/CD Elements

| Element | Present? | Notes |
|---------|----------|-------|
| PyInstaller spec | YES | Complete |
| Inno Setup script | YES | Complete |
| ci.yml | YES | Ubuntu only |
| Windows CI runner | NO | Self-hosted only |
| PyInstaller in CI | NO | Not configured |
| Release workflow | NO | Not defined |
| Version tagging | NO | Manual only |

## 8. Verification Without Execution

### PyInstaller Available
```
Package: pyinstaller
Version: 6.18.0
Location: venv/Lib/site-packages
```

### Spec File Valid
- Entry point exists: `src/api/main.py`
- Data files exist: `src/static/`, `src/db/migrations/`

### Inno Setup Requirements
- Requires Windows
- Requires Inno Setup 6+ installed
- Requires signed code (optional)

## Conclusions

1. **PyInstaller spec exists** and is configured correctly
2. **Inno Setup script exists** for Windows installer
3. **Build automation script exists** (`build.py`)
4. **CI runs on Ubuntu** - no Windows build in CI
5. **Linting/typing soft failures** in CI (continue-on-error)
6. **No automated release workflow** defined
7. **Self-hosted runner** required for E2E tests
8. **Dry run NOT executed** - would modify filesystem
