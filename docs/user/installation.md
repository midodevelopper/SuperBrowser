# Installation Guide

## System Requirements

| Requirement | Minimum |
|-------------|---------|
| OS | Windows 10/11 or Windows Server 2019+ |
| RAM | 8 GB |
| Disk | 2 GB free space |
| Network | Internet access for Playwright browser download |

---

## Installation Methods

### Method 1: Installer (Recommended)

1. Download `SuperBrowser-Setup.exe` from releases
2. Run the installer (requires Administrator)
3. Follow the installation wizard
4. Wait for Playwright browser download to complete

The installer will:
- Install binaries to `%ProgramFiles%\SuperBrowser\`
- Create data directories in `%ProgramData%\SuperBrowser\`
- Register Windows services
- Download Playwright Chromium browser

### Method 2: Manual Installation (Development)

1. **Prerequisites:**
   - Python 3.11 installed
   - Git (optional)

2. **Clone/Download repository:**
   ```powershell
   git clone https://github.com/your-org/super-browser.git
   cd super-browser
   ```

3. **Create virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

4. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

5. **Install Playwright browsers:**
   ```powershell
   python -m playwright install chromium
   ```

6. **Run the engine:**
   ```powershell
   python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
   ```

---

## Post-Installation

### Verify Installation

```powershell
# Check engine health
curl http://127.0.0.1:8000/api/v1/health
```

Expected response:
```json
{"status": "healthy"}
```

### Service Status (Installer method)

```powershell
# Check services
sc query SuperBrowserEngine
sc query SuperBrowserNativeShim
```

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SB_DEV_TOKEN` | API authentication token | (required) |
| `SB_DATA_DIR` | Data directory override | `%ProgramData%\SuperBrowser\data` |
| `SB_LOG_LEVEL` | Log level (debug/info/warn/error) | `info` |

### Setting the Token

```powershell
# PowerShell - Session only
$env:SB_DEV_TOKEN = "your-secure-token"

# PowerShell - Permanent (User)
[Environment]::SetEnvironmentVariable("SB_DEV_TOKEN", "your-secure-token", "User")
```

---

## Uninstallation

### Installer Method
1. Open Windows Settings > Apps
2. Find "Super Browser"
3. Click Uninstall

### Manual Method
1. Stop the engine (Ctrl+C or close terminal)
2. Delete the project directory
3. Optionally delete data: `%ProgramData%\SuperBrowser\`

---

## Troubleshooting

### Engine won't start

1. Check if port 8000 is in use:
   ```powershell
   netstat -an | findstr "8000"
   ```

2. Check Python version:
   ```powershell
   python --version  # Should be 3.11.x
   ```

3. Verify dependencies installed:
   ```powershell
   pip list | findstr -i "fastapi playwright"
   ```

### Playwright browser not found

```powershell
python -m playwright install chromium
```

### Permission denied errors

Run PowerShell as Administrator for:
- Service installation
- Data directory access in `%ProgramData%`

