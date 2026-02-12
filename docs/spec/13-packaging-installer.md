# 13. Packaging & Installer

## 13.1 Overview

| Aspect | Tool |
|--------|------|
| Python bundling | PyInstaller (onedir mode) |
| Windows installer | Inno Setup |
| Output | `SuperBrowser-Setup.exe` |

---

## 13.2 PyInstaller Configuration

**File:** `install/pyinstaller.spec`

```python
# -*- mode: python ; coding: utf-8 -*-
# Build: pyinstaller --noconfirm install/pyinstaller.spec

block_cipher = None

import os
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
src_dir = project_root / 'src'
templates_dir = src_dir / 'anti_detect' / 'templates'

a = Analysis(
    ['src/api/main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(templates_dir), 'anti_detect/templates'),
        (str(project_root / 'src' / 'playwright' / 'init_scripts'), 'playwright/init_scripts'),
    ],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=['tests', 'native'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='super-browser',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    name='super-browser'
)
```

### Build Command
```powershell
pyinstaller --noconfirm --onedir install/pyinstaller.spec
```

### Output Structure
```
dist/
└── super-browser/
    ├── super-browser.exe
    ├── anti_detect/templates/
    ├── playwright/init_scripts/
    └── [Python dependencies]
```

---

## 13.3 Inno Setup Configuration

**File:** `install/installer.iss`

### Setup Section
```iss
[Setup]
AppId={{SUPER-BROWSER-GUID}}
AppName=Super Browser
AppVersion=0.1.0
DefaultDirName={pf}\SuperBrowser
DefaultGroupName=Super Browser
UninstallDisplayIcon={app}\super-browser.exe
Compression=lzma
SolidCompression=yes
OutputBaseFilename=SuperBrowser-Setup
PrivilegesRequired=admin
DisableProgramGroupPage=yes
```

### Files Section
```iss
[Files]
; Engine EXE and dependencies
Source: "dist\super-browser\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

; Native components
Source: "native\network-shim\target\release\network-shim.exe"; DestDir: "{app}\native"
Source: "native\os-helper\os-helper.exe"; DestDir: "{app}\native"
Source: "native\os-helper\scripts\*"; DestDir: "{app}\native\scripts"; Flags: recursesubdirs
```

### Directories
```iss
[Dirs]
Name: "{commonappdata}\SuperBrowser\data"
Name: "{commonappdata}\SuperBrowser\logs"
Name: "{commonappdata}\SuperBrowser\exports"
```

### Post-Install Actions
```iss
[Run]
; Initialize data directory
Filename: "{app}\super-browser.exe"; Parameters: "--init-data-dir"; Flags: runhidden

; Register services
Filename: "sc.exe"; Parameters: "create SuperBrowserNativeShim binPath= ""{app}\native\network-shim.exe"" start= auto"
Filename: "sc.exe"; Parameters: "create SuperBrowserEngine binPath= ""{app}\super-browser.exe --service"" start= delayed-auto"

; Install Playwright browsers
Filename: "{app}\super-browser.exe"; Parameters: "--install-playwright"; Flags: runhidden waituntilterminated
```

### Uninstall Actions
```iss
[UninstallRun]
Filename: "sc.exe"; Parameters: "stop SuperBrowserEngine"; Flags: runhidden
Filename: "sc.exe"; Parameters: "delete SuperBrowserEngine"; Flags: runhidden
Filename: "sc.exe"; Parameters: "stop SuperBrowserNativeShim"; Flags: runhidden
Filename: "sc.exe"; Parameters: "delete SuperBrowserNativeShim"; Flags: runhidden
```

---

## 13.4 Build Process

### Prerequisites
- Python 3.11 with venv
- PyInstaller installed
- Inno Setup 6+ installed
- Native binaries built (if including M4)

### Steps
```powershell
# 1. Activate venv
.\venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
pip install pyinstaller

# 3. Build Python bundle
pyinstaller --noconfirm install/pyinstaller.spec

# 4. Build installer (requires Inno Setup)
iscc install/installer.iss

# 5. Output
# dist/SuperBrowser-Setup.exe
```

---

## 13.5 Installation Paths

| Component | Path |
|-----------|------|
| Binaries | `%ProgramFiles%\SuperBrowser\` |
| Data | `%ProgramData%\SuperBrowser\data\` |
| Database | `%ProgramData%\SuperBrowser\data\superbrowser.sqlite` |
| Logs | `%ProgramData%\SuperBrowser\logs\` |
| Exports | `%ProgramData%\SuperBrowser\exports\` |
| Tokens | `%ProgramData%\SuperBrowser\*.token` |

---

## 13.6 Post-Install Verification

After installation:
1. Services registered: `SuperBrowserEngine`, `SuperBrowserNativeShim`
2. Playwright browsers installed
3. Database initialized
4. API accessible at `http://127.0.0.1:8000/api/v1/health`

