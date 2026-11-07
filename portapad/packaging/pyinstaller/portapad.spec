# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-folder bundle for Portapad."""

from pathlib import Path
import sys

project_root = Path(SPECPATH).resolve().parents[2]
program_root = project_root / "portapad"
source = program_root / "portapad.py"
icon_dir = program_root / "assets" / "icons"
bundle_name = "Portapad" if sys.platform == "win32" else "portapad"
executable_icon = icon_dir / ("portapad.ico" if sys.platform == "win32" else "portapad.png")

datas = [
    (str(icon_dir / "portapad.png"), "icons"),
    (str(icon_dir / "portapad.svg"), "icons"),
    (str(program_root / "README.md"), "."),
]

hiddenimports = [
    "PyQt6.QtPdf",
    "PyQt6.QtPdfWidgets",
    "pdf_join",
    "pypdf",
]

excludes = [
    "PyQt6.QtWebEngineCore",
    "PyQt6.QtWebEngineWidgets",
    "PyQt6.QtWebEngineQuick",
    "PySide2",
    "PySide6",
    "PyQt5",
]

a = Analysis(
    [str(source)],
    pathex=[str(program_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=bundle_name,
    icon=str(executable_icon),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=bundle_name,
)
