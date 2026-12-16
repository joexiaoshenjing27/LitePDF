# LitePDF — Lightweight Local PDF Reader & Annotator (Windows & macOS)

Built with Python 3.10+, PySide6 (Qt6), and PyMuPDF (`pymupdf`).  
For full documentation, 11-language & Light/Dark theme details, and pre-built Windows & macOS installers, see the root [README.md](../README.md) ([简体中文](../README_ZH.md)).

## Quick Run (Windows)

```powershell
cd pdf_annotator
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py sample_bilingual.pdf
```

## Quick Run (macOS)

```bash
cd pdf_annotator
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py sample_bilingual.pdf
```

## Build Windows Setup Installer (Start Menu + Uninstaller + .pdf Association)

Double-click `build_installer.bat` inside `pdf_annotator/`. When finished, the standard Windows installer will be highlighted automatically at:

`pdf_annotator\installer_output\LitePDF_Setup_1.3.3.exe`

To build a portable standalone executable only (`dist\LitePDF.exe`), double-click `build_exe.bat`.

## Build macOS `.app` Bundle & `.dmg` Disk Image

```bash
cd pdf_annotator
.venv/bin/python -m pip install -r requirements.txt pyinstaller
chmod +x build_mac.sh
./build_mac.sh
```

Outputs `pdf_annotator/installer_output/LitePDF_<ver>_macOS_M-Series_arm64.dmg` (Apple Silicon) or `LitePDF_<ver>_macOS_Intel_x86_64.dmg` (Intel).

## Keyboard Shortcuts

| Windows | macOS | Action |
| :--- | :--- | :--- |
| `Ctrl+O` | `⌘O` | Open local PDF file |
| `Ctrl+B` | `⌘B` | Toggle page thumbnails sidebar |
| `Ctrl+S` | `⌘S` | Save immediately (or open Save As when already saved) |
| `Ctrl+Shift+S` | `⇧⌘S` | Save As new PDF file |
| `Ctrl+,` | `⌘,` | Open Settings (Language & Theme) |
| `V` / `Esc` | `V` / `Esc` | Select / Browse / Copy text mode |
| `T` | `T` | Resizable Text Box tool |
| `P` / `H` / `E` | `P` / `H` / `E` | Pen / Smart Highlighter / Vector Eraser |
| `Delete` / `Backspace` | `Delete` / `⌫` | Delete selected text box (when not typing) |
| `Ctrl+Z` / `Ctrl+Y` | `⌘Z` / `⇧⌘Z` | Global Undo / Redo |
| `Ctrl + Wheel` | `⌘ + Scroll` / Pinch | Cursor-centered smooth zoom |
| `Space + Left Drag` / `Middle Drag` | `Space + Drag` | Temporary hand pan |
