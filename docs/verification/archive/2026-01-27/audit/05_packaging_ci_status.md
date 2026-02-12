# Packaging & CI Status Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Deep Current-State Audit

## 1. Packaging Files

### PyInstaller

**File:** `packaging/superbrowser.spec`

Key Configuration:
- Entry point: `src/api/main.py`
- Mode: `onedir`
- Bundled data: `static/`, `db/migrations/`
- Console: True (service mode)

### Inno Setup

**File:** `packaging/installer.iss`

Key Configuration:
- App Name: Super Browser
- Version: 0.1.0
- Privileges: admin
- Min Windows: 10.0

Installation Directories:
```
{pf}\SuperBrowser\              - Application
{commonappdata}\SuperBrowser\   - Data/Logs
```

Service Registration:
- SuperBrowserNativeShim (auto start)
- SuperBrowserEngine (delayed start)

### Other Packaging Files

| File | Purpose |
|------|---------|
| `packaging/build.py` | Build automation |
| `packaging/version_info.txt` | Windows version resource |
| `packaging/README.md` | Build documentation |

## 2. GitHub Actions CI

### Workflows

**Location:** `.github/workflows/`

| File | Purpose |
|------|---------|
| `ci.yml` | Main CI pipeline |
| `e2e-privileged.yml` | E2E tests (self-hosted) |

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

Purpose: E2E tests on self-hosted Windows runner
Labels: `self-hosted, windows, x64, lab-vm`

## 3. Build Commands

### Development
```bash
pip install -r requirements.txt
python -m uvicorn src.api.main:app --reload
```

### PyInstaller Build
```bash
pip install pyinstaller
pyinstaller packaging/superbrowser.spec
# Output: dist/superbrowser/
```

### Installer Build (Windows)
```bash
iscc packaging/installer.iss
# Output: dist/SuperBrowser-Setup.exe
```

## 4. Missing CI/CD Elements

| Element | Status | Priority |
|---------|--------|----------|
| PyInstaller build in CI | ❌ Missing | High |
| Windows runner | ❌ Missing | High |
| Inno Setup automation | ❌ Missing | Medium |
| Native Rust build | ❌ Missing | M4 |
| Native Go build | ❌ Missing | M4 |
| Release workflow | ❌ Missing | Medium |
| Version tagging | ❌ Missing | Medium |

## 5. Dependencies

### requirements.txt
```
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
aiosqlite>=0.20.0
structlog>=24.1.0
pydantic>=2.9.0
playwright>=1.51.0
httpx>=0.27.0
portalocker>=2.10.0
PyYAML>=6.0
click>=8.1.0
pyinstaller>=6.3.0,<7.0.0
```

### Installed Versions (Runtime Test)
- Python: 3.14.2
- FastAPI: 0.128.0
- uvicorn: 0.40.0
- Playwright: installed (version check failed)

## Conclusions

1. **PyInstaller spec is complete** and configured
2. **Inno Setup script is comprehensive**
3. **CI runs on Ubuntu** - no Windows build automation
4. **Linting/typing are soft failures** in CI
5. **No release workflow** defined
6. **Native builds NOT in CI** - M4 blocker
