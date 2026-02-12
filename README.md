# Super Browser

Local multi-profile browser manager with anti-detection capabilities.

**Version:** 1.1.0 (M0-M3 complete)

## Overview

Super Browser is a CLI-first browser automation engine that provides:

- **Profile Management**: Create, manage, and run multiple browser profiles with isolated data
- **Persistent Sessions**: Playwright-based persistent browser contexts with cookie/storage management
- **Anti-Detection**: Comprehensive fingerprint manipulation (canvas, WebGL, audio, navigator, etc.)
- **GUI**: Electron + React desktop application for visual profile management
- **Cloud Sync Server**: Separate sync server for cross-device profile synchronization
- **Native Helpers**: TLS/JA3 fingerprint control, DNS manipulation, MAC spoofing (Windows)

## Implementation Status

| Milestone | Status | Description |
|-----------|--------|-------------|
| M0 | Complete | Project bootstrap, FastAPI skeleton, DB migrations |
| M1 | Complete | Profiles CRUD, Playwright integration, Locking |
| M2 | Complete | Sessions, Cookies, Bookmarks, Extensions, Bulk operations |
| M3 | Complete | Anti-detection policies, Presets, JS injection |
| M4 | Placeholder | NativeShim (Rust), OSHelper (Go) - clients only |

## Requirements

- Python 3.11+
- Node.js 18+ (for GUI)
- Windows 10/11

## Quick Start

### Automated Setup

```powershell
.\scripts\setup_dev.ps1
```

This creates a virtual environment, installs all dependencies, and runs database migrations.

### Manual Setup

```powershell
# Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -e ".[dev,windows]"
python -m playwright install chromium

# Start the backend
python -m uvicorn src.api.main:app --reload --port 8000

# Start the GUI (separate terminal)
cd gui
npm install
npm run dev
```

### API Access

When the engine is running:

- **Base URL**: `http://127.0.0.1:8000/api/v1`
- **OpenAPI Docs**: `http://127.0.0.1:8000/api/v1/docs`
- **Health Check**: `http://127.0.0.1:8000/api/v1/health`

### Example API Calls

```powershell
# Set token
$headers = @{"X-Local-Token" = "your-token"; "Content-Type" = "application/json"}

# Check health
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health"

# Create profile
$body = '{"name": "Test Profile", "group_name": "default"}'
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles" -Method POST -Headers $headers -Body $body

# List profiles
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/profiles" -Headers $headers
```

## Documentation

Full documentation: [docs/README.md](docs/README.md)

| Document | Description |
|----------|-------------|
| [Documentation Index](docs/README.md) | All documentation links |
| [Specification](docs/spec/index.md) | Technical specification (18 documents) |
| [Quick Start](docs/user/quickstart.md) | Getting started guide |
| [Advanced Features](docs/user/advanced-features.md) | Anti-detection features guide |
| [CLI Reference](docs/user/cli-reference.md) | API/CLI usage |
| [Installation](docs/user/installation.md) | Installation guide |
| [Contributing](docs/developer/contributing.md) | Developer guide |

## Project Structure

```
super-browser/
  .gitignore
  README.md
  CHANGELOG.md
  IMPLEMENTATION_PLAN.md
  pyproject.toml
  requirements.txt
  src/                    # Backend engine (FastAPI)
  server/                 # Cloud sync server (separate concern)
  gui/                    # Electron + React frontend
  native/                 # Rust network shim / Go OS helper
  tests/                  # Test suite
  scripts/                # Build, verification, and dev helper scripts
  tools/                  # Analysis and diagnostic tools
  packaging/              # PyInstaller & Inno Setup
  docs/                   # All documentation
  data/                   # Seed/test data
```

## Testing

```powershell
# Run all tests
pytest tests/ -v

# Unit tests only
pytest tests/unit -v

# Integration tests
pytest tests/integration -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

## Developer Scripts

| Script | Purpose |
|--------|---------|
| `scripts/setup_dev.ps1` | Set up development environment from scratch |
| `scripts/clean_artifacts.ps1` | Remove all regenerable caches and build artifacts |
| `scripts/verify_m0_m3.ps1` | Run M0-M3 verification suite |
| `scripts/build_native.py` | Build native components |

## License

Proprietary - All rights reserved.
