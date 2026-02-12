# Packaging & CI Status Report

**Date:** 2026-01-26
**Auditor:** Claude (Opus 4.5) - Read-Only Audit

## 1. Packaging Files

| File | Purpose |
|------|---------|
| `packaging/superbrowser.spec` | PyInstaller specification |
| `packaging/installer.iss` | Inno Setup script |
| `packaging/build.py` | Build automation |
| `packaging/version_info.txt` | Windows version resource |
| `packaging/README.md` | Packaging documentation |

## 2. PyInstaller Configuration

- Entry point: `src/api/main.py`
- Mode: `onedir`
- Compression: UPX enabled
- Console: True (for service mode)

### Bundled Data
- `src/static/` → `static/`
- `src/db/migrations/` → `db/migrations/`

## 3. Inno Setup Configuration

- App Name: Super Browser
- Version: 0.1.0
- Privileges: Admin required
- Min Windows: 10.0

### Installation Directories
- `{pf}\SuperBrowser\` - Application
- `{commonappdata}\SuperBrowser\data\` - Database
- `{commonappdata}\SuperBrowser\logs\` - Logs

### Service Registration
- SuperBrowserNativeShim (auto start)
- SuperBrowserEngine (delayed start)

## 4. GitHub Actions CI

### Workflows
- `ci.yml` - Main CI pipeline
- `e2e-privileged.yml` - E2E tests

### CI Pipeline Stages
1. Checkout
2. Setup Python 3.11
3. Install dependencies
4. Lint with ruff (soft fail)
5. Type check with mypy (soft fail)
6. Run unit tests
7. Run integration tests
8. Build package

### Missing from CI
- PyInstaller build
- Windows runner
- Inno Setup automation
- Release workflow

## 5. Build Commands

```bash
# PyInstaller build
pyinstaller packaging/superbrowser.spec
# Output: dist/superbrowser/

# Installer build (Windows + Inno Setup)
iscc packaging/installer.iss
# Output: dist/SuperBrowser-Setup.exe
```

## Conclusions

1. **PyInstaller spec is complete**
2. **Inno Setup script is comprehensive**
3. **CI runs on Ubuntu** - no Windows build
4. **No release automation** defined
