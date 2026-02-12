# ADR 0003 — Packaging with PyInstaller + Inno Setup

## Context

Deliverable requirement: Windows installer (EXE) with one-time UAC elevation. Project implemented in Python, must be installed on Windows VM.

Options considered:
- PyInstaller (onefile vs onedir)
- cx_Freeze
- Nuitka
- For installer: Inno Setup, WiX, NSIS

## Decision

1. **Use PyInstaller** to bundle Python engine into EXE
   - Mode: `onedir` for MVP
   - Avoids onefile CPU extraction overhead at startup

2. **Use Inno Setup** (.iss) for Windows installer
   - Well-documented
   - Simple scripting
   - Good Windows integration

3. **Post-install step:** Run `super-browser.exe --install-playwright`
   - Uses embedded Python interpreter
   - Downloads Playwright browsers
   - Avoids bundling large browser binaries

## Status

**Accepted (Locked)**

## Consequences

### Positive
- Single installer for end users
- One-time UAC prompt
- Clean installation/uninstallation
- `onedir` mode has faster startup than `onefile`

### Negative
- Installer size large but acceptable
- Devs must provide Inno Setup script and build instructions
- Requires Inno Setup installed for building

### Implementation Notes
- PyInstaller spec file at `install/pyinstaller.spec`
- Inno Setup script at `install/installer.iss`
- Build requires Python 3.11 venv and Inno Setup 6+

## Risks

- PyInstaller may miss hidden imports (requires testing)
- Inno Setup service registration may need admin testing
- Large installer size (~200MB+ with Playwright browsers)

