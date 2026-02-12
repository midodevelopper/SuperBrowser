# 12. CI/CD Plan

## 12.1 Overview

| Aspect | Value |
|--------|-------|
| Platform | GitHub Actions |
| Runner | Self-hosted Windows VM |
| Labels | `self-hosted, windows, x64, lab-vm` |

---

## 12.2 Pipeline Stages

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│    Lint     │ -> │    Test     │ -> │    Build    │ -> │   Package   │
│  (ruff)     │    │  (pytest)   │    │ (pyinstaller│    │ (inno setup)│
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

---

## 12.3 GitHub Actions Workflow

### Unit/Integration Tests (Cloud Runner)

```yaml
name: Test
on: [push, pull_request]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install ruff
      - run: ruff check src/

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pytest tests/unit tests/integration -v --cov=src
```

### E2E Tests (Self-Hosted Runner)

```yaml
name: E2E
on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  e2e:
    runs-on: [self-hosted, windows, x64, lab-vm]
    steps:
      - uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Install Playwright
        run: python -m playwright install chromium

      - name: Run E2E tests
        run: pytest tests/e2e -v
        env:
          SB_API_BASE: http://127.0.0.1:8000/api/v1
          SB_TOKEN: ${{ secrets.SB_DEV_TOKEN }}

      - name: Upload artifacts on failure
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: e2e-artifacts
          path: |
            logs/
            traces/
```

---

## 12.4 Self-Hosted Runner Setup

### Requirements
- Windows 10/11 or Windows Server
- Python 3.11 installed
- GitHub Actions runner installed
- Labels configured: `self-hosted, windows, x64, lab-vm`

### Registration
```powershell
# Download runner
mkdir actions-runner && cd actions-runner
Invoke-WebRequest -Uri https://github.com/actions/runner/releases/download/v2.x.x/actions-runner-win-x64-2.x.x.zip -OutFile runner.zip
Expand-Archive -Path runner.zip

# Configure
.\config.cmd --url https://github.com/OWNER/REPO --token TOKEN --labels "self-hosted,windows,x64,lab-vm"

# Install as service
.\svc.cmd install
.\svc.cmd start
```

---

## 12.5 Artifact Collection

On test failure, collect:
- Engine logs (`%ProgramData%\SuperBrowser\logs\`)
- Playwright traces
- Database snapshot (sanitized)
- NativeShim/OSHelper logs

---

## 12.6 Build Pipeline

```yaml
name: Build
on:
  release:
    types: [published]

jobs:
  build:
    runs-on: [self-hosted, windows, x64, lab-vm]
    steps:
      - uses: actions/checkout@v4

      - name: Build with PyInstaller
        run: pyinstaller --noconfirm install/pyinstaller.spec

      - name: Build installer
        run: iscc install/installer.iss

      - name: Upload installer
        uses: actions/upload-artifact@v4
        with:
          name: SuperBrowser-Setup
          path: dist/SuperBrowser-Setup.exe
```

