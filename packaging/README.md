# Super Browser Packaging

This directory contains the build and packaging configuration for Super Browser.

## Prerequisites

### Python Build
- Python 3.11+
- PyInstaller: `pip install pyinstaller`

### Rust Build (NativeShim)
- Rust 1.70+: https://rustup.rs/
- Visual Studio Build Tools (Windows)

### Go Build (OSHelper)
- Go 1.21+: https://go.dev/

### Installer
- Inno Setup 6+: https://jrsoftware.org/isinfo.php

## Build Commands

### Full Build

```bash
# Build everything
python packaging/build.py --release

# Build specific components
python packaging/build.py --skip-rust --skip-go  # Python only
python packaging/build.py --skip-python          # Native only
```

### Manual Builds

```bash
# Python (PyInstaller)
pyinstaller packaging/superbrowser.spec

# Rust (NativeShim)
cd native/network-shim
cargo build --release

# Go (OSHelper)
cd native/os-helper
go build -o os-helper.exe ./src
```

### Create Installer

```bash
# After building all components
iscc packaging/installer.iss
```

## Output Structure

After a successful build, the `dist/` directory will contain:

```
dist/
├── superbrowser/              # Python application
│   ├── superbrowser.exe
│   └── ...
├── native/
│   ├── native-shim.exe        # NativeShim service
│   └── os-helper.exe          # OSHelper wrapper
├── scripts/
│   ├── change-mac.ps1
│   ├── change-device-name.ps1
│   └── ...
├── static/
│   └── ...
├── VERSION
└── installer/
    └── SuperBrowserSetup-0.1.0.exe
```

## Installation Locations

When installed, Super Browser uses these directories:

- **Program Files**: `C:\Program Files\Super Browser\`
  - `superbrowser.exe` - Main engine
  - `native/` - Native components
  - `scripts/` - PowerShell scripts
  - `static/` - Static files

- **ProgramData**: `C:\ProgramData\SuperBrowser\`
  - `data/` - SQLite database
  - `profiles/` - Browser profile data
  - `logs/` - Application logs

## Windows Service

The NativeShim service is registered as:
- **Service Name**: `SuperBrowserNativeShim`
- **Display Name**: `Super Browser Network Shim`
- **Start Type**: Manual
- **Recovery**: Restart on failure

Service commands:
```cmd
# Start service
sc start SuperBrowserNativeShim

# Stop service
sc stop SuperBrowserNativeShim

# Query status
sc query SuperBrowserNativeShim
```

## Development Mode

For development without packaging:

```bash
# Run Python engine directly
python -m src.api.main

# Run NativeShim in standalone mode
cargo run --manifest-path native/network-shim/Cargo.toml

# Run OSHelper
go run native/os-helper/src/main.go status
```
