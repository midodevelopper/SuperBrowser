# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Super Browser Engine

This builds the main Python application into a standalone executable.
The native components (NativeShim, OSHelper) are built separately.

Build command:
    pyinstaller packaging/superbrowser.spec
"""

import os
import sys
from pathlib import Path

# Project root directory
project_root = Path(SPECPATH).parent

# Analysis configuration
a = Analysis(
    [str(project_root / 'src' / 'api' / 'main.py')],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        # Static files for test harness
        (str(project_root / 'src' / 'static'), 'static'),
        # Database migrations
        (str(project_root / 'src' / 'db' / 'migrations'), 'db/migrations'),
    ],
    hiddenimports=[
        # FastAPI and dependencies
        'uvicorn',
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'starlette',
        'pydantic',
        'pydantic_core',
        # Database
        'aiosqlite',
        'sqlite3',
        # Logging
        'structlog',
        # HTTP client
        'httpx',
        'httpcore',
        # Browser automation
        'playwright',
        'playwright.async_api',
        # Our modules
        'src.api',
        'src.api.routes',
        'src.api.schemas',
        'src.db',
        'src.core',
        'src.native_client',
        'src.anti_detect',
        'src.logging',
        'src.engine',
        'src.storage',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'PIL',
        'cv2',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# Create PYZ archive
pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=None,
)

# Create EXE
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='superbrowser',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Console app for service mode
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / 'packaging' / 'icon.ico') if (project_root / 'packaging' / 'icon.ico').exists() else None,
    version=str(project_root / 'packaging' / 'version_info.txt') if (project_root / 'packaging' / 'version_info.txt').exists() else None,
)

# Create COLLECT for distribution
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='superbrowser',
)
