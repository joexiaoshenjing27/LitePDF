# LitePDF — Lightweight Local PDF Reader & Annotator for Windows

Built with Python 3.10+, PySide6 (Qt6), and PyMuPDF (`pymupdf`).

## Quick Run (Windows)

```powershell
cd pdf_annotator
pip install -r requirements.txt
python main.py
```

## Build Windows Setup Installer (Start Menu + Uninstaller + .pdf Association)

Double-click `build_installer.bat` inside `pdf_annotator/`. When finished, the standard Windows installer will be highlighted automatically at:

`pdf_annotator\installer_output\LitePDF_Setup_1.0.0.exe`

To build a portable standalone executable only (`dist\LitePDF.exe`), double-click `build_exe.bat`.

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+O` | Open local PDF file |
| `Ctrl+S` | Save immediately (or open Save As when already saved) |
| `Ctrl+Shift+S` | Save As new PDF file |
| `V` / `Esc` | Select / Browse / Copy text mode |
| `T` | Resizable Text Box tool |
| `P` / `H` / `E` | Pen / Smart Highlighter / Vector Eraser |
| `Delete` / `Backspace` | Delete selected text box (when not typing) |
| `Ctrl+Z` / `Ctrl+Y` | Global Undo / Redo |
| `Ctrl + Wheel` | Cursor-centered zoom |
| `Space + Left Drag` / `Middle Drag` | Temporary hand pan |
