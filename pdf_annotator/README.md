# LitePDF — Lightweight Local PDF Reader & Annotator for Windows

Built with Python 3.10+, PySide6 (Qt6), and PyMuPDF (`pymupdf`).  
For full documentation, 11-language & Light/Dark theme details, and pre-built Windows Installers, see the root [README.md](../README.md) ([简体中文](../README_ZH.md)).

## Quick Run (Windows)

```powershell
cd pdf_annotator
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py sample_bilingual.pdf
```

## Build Windows Setup Installer (Start Menu + Uninstaller + .pdf Association)

Double-click `build_installer.bat` inside `pdf_annotator/`. When finished, the standard Windows installer will be highlighted automatically at:

`pdf_annotator\installer_output\LitePDF_Setup_1.2.3.exe`

To build a portable standalone executable only (`dist\LitePDF.exe`), double-click `build_exe.bat`.

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+O` | Open local PDF file |
| `Ctrl+B` | Toggle page thumbnails sidebar |
| `Ctrl+S` | Save immediately (or open Save As when already saved) |
| `Ctrl+Shift+S` | Save As new PDF file |
| `V` / `Esc` | Select / Browse / Copy text mode |
| `T` | Resizable Text Box tool |
| `P` / `H` / `E` | Pen / Smart Highlighter / Vector Eraser |
| `Delete` / `Backspace` | Delete selected text box (when not typing) |
| `Ctrl+Z` / `Ctrl+Y` | Global Undo / Redo |
| `Ctrl + Wheel` | Cursor-centered zoom |
| `Space + Left Drag` / `Middle Drag` | Temporary hand pan |
