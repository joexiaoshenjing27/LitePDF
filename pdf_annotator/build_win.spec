# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for Windows standalone LitePDF executable.

Usage on Windows:
    pip install -r requirements.txt pyinstaller
    pyinstaller build_win.spec
"""

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=[("assets", "assets")],
    hiddenimports=[
        "pymupdf",
        "fitz",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "test"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="LitePDF",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Windowed GUI app (no console window)
    icon="assets/app_icon.ico",
    disable_windowed_traceback=False,
)
