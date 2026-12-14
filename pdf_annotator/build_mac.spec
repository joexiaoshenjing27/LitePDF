# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build spec for macOS native LitePDF.app bundle.

Usage on macOS:
    pip install -r requirements.txt pyinstaller
    pyinstaller --clean --noconfirm build_mac.spec
"""

from pathlib import Path
import re

_init_text = Path("__init__.py").read_text(encoding="utf-8")
_ver_match = re.search(r'__version__\s*=\s*"([^"]+)"', _init_text)
APP_VERSION = _ver_match.group(1) if _ver_match else "1.3.0"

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
    [],
    exclude_binaries=True,
    name="LitePDF",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX breaks macOS codesign
    console=False,
    argv_emulation=False,  # Qt handles QFileOpenEvent natively without Carbon argv_emulation
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="LitePDF",
)

app = BUNDLE(
    coll,
    name="LitePDF.app",
    icon="assets/app_icon.icns",
    bundle_identifier="com.litepdf.annotator",
    version=APP_VERSION,
    info_plist={
        "CFBundleName": "LitePDF",
        "CFBundleDisplayName": "LitePDF",
        "CFBundleIdentifier": "com.litepdf.annotator",
        "CFBundleVersion": APP_VERSION,
        "CFBundleShortVersionString": APP_VERSION,
        "CFBundlePackageType": "APPL",
        "NSHighResolutionCapable": True,
        "NSSupportsAutomaticGraphicsSwitching": True,
        "LSMinimumSystemVersion": "12.0",
        "LSApplicationCategoryType": "public.app-category.productivity",
        "CFBundleDocumentTypes": [
            {
                "CFBundleTypeName": "PDF Document",
                "CFBundleTypeRole": "Editor",
                "LSHandlerRank": "Alternate",
                "LSItemContentTypes": ["com.adobe.pdf"],
                "CFBundleTypeExtensions": ["pdf"],
                "CFBundleTypeIconFile": "app_icon.icns",
            }
        ],
    },
)
