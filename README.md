<p align="center">
  <img src="pdf_annotator/assets/app_icon.png" width="96" height="96" alt="LitePDF Icon">
</p>

# LitePDF — Lightweight Local PDF Reader & Annotator for Windows

**English** | [简体中文](README_ZH.md)

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?logo=windows)](https://github.com/joexiaoshenjing27/LitePDF)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Release](https://img.shields.io/badge/Release-v1.2.3-10B981)](https://github.com/joexiaoshenjing27/LitePDF/releases/latest)
[![Languages](https://img.shields.io/badge/Languages-11%20Supported-0EA5E9)](https://github.com/joexiaoshenjing27/LitePDF)
[![Theme](https://img.shields.io/badge/Theme-Light%20%26%20Dark-6366F1)](https://github.com/joexiaoshenjing27/LitePDF)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built with](https://img.shields.io/badge/Built%20with-Google%20Antigravity%20%26%20Gemini-4285F4)](https://antigravity.google)

---

## ⬇️ Download (Windows 10 / 11)

👉 **[Go to the Latest Releases Download Page](https://github.com/joexiaoshenjing27/LitePDF/releases/latest)**

<p align="center">
  <a href="https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_Setup_1.2.3.exe"><img src="https://img.shields.io/badge/⬇_Download_Installer_(Recommended)-LitePDF__Setup__1.2.3.exe-10B981?style=for-the-badge&logo=windows" alt="Download Windows Installer"></a>
  <a href="https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF.exe"><img src="https://img.shields.io/badge/⬇_Download_Portable-LitePDF.exe-0078D6?style=for-the-badge&logo=windows" alt="Download Portable EXE"></a>
</p>

| Package | Recommendation | What it includes |
|---|---|---|
| **[LitePDF_Setup_1.2.3.exe](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_Setup_1.2.3.exe)** | **Recommended (Installer Priority)** | Standard Windows setup wizard — creates Start Menu & Desktop shortcuts, registers `.pdf` **Open With / Default App** support, includes a clean uninstaller, and **upgrades existing versions in place** while keeping your settings. |
| **[LitePDF.exe](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF.exe)** | Portable | Single standalone executable — no installation required, double-click to run directly. |

> ✅ **End Users**: No Python or external runtime is required when using the installer or portable executable. Simply download **`LitePDF_Setup_1.2.3.exe`** from the [Releases page](https://github.com/joexiaoshenjing27/LitePDF/releases/latest) and run it (safe to install directly over older versions).  
> ⚠️ **Note**: Do **not** download *"Source code (zip)"* unless you are a developer running or building from Python source.

---

## ✨ Key Features

- **Zero Windows File Locks**: Reads PDF bytes completely into memory (`Path.read_bytes()` → PyMuPDF memory stream) without holding an OS file lock, ensuring seamless auto-saves on Windows.
- **Native PDF `/Annots` + Atomic Auto-Save**: Annotations (`FreeText` with CJK `china-s` support, `Ink`, `Highlight`) are saved as standard PDF annotations readable by Microsoft Edge, Google Chrome, and Adobe Acrobat. Edits auto-save atomically after a 1.5-second debounce (`os.replace()`).
- **11 Popular World Languages (Live Switch in Settings)**:
  - `English`, `简体中文`, `繁體中文`, `日本語`, `한국어`, `Español`, `Français`, `Deutsch`, `Português`, `Русский`, `Italiano`
- **Light & Dark Theme Switching (Live Switch in Settings)**:
  - Switch seamlessly between **Light (*Archival Studio*)** and **Dark (*Midnight Desk*)** modes using visual workspace preview cards in **Settings** (`⚙️`), updating the segmented toolbar, vector icons, popovers, scrollbars, canvas backdrop, and Windows 10/11 native title bar immediately while keeping PDF pages crisp white.
- **Fast Virtualized Rendering, Drag-and-Drop & Smart Annotations**:
  - Open local files via `Ctrl+O`, the empty-state welcome card, or **dragging and dropping any `.pdf`** into the window; continuous vertical scrolling with an LRU page cache and ±1 page prefetching.
  - Character-accurate PDF text selection & smart highlight (with horizontal strip fallback for scanned pages).
  - Resizable & draggable inline IME text boxes, smooth Bezier ballpoint pen & chisel-tip marker, object-level vector eraser, and global Undo/Redo (`Ctrl+Z` / `Ctrl+Y`).

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+O` | Open local PDF file |
| `Ctrl+B` | Toggle multi-page thumbnail sidebar |
| `Ctrl+S` | Save immediately when modified (or open Save As when clean) |
| `Ctrl+Shift+S` | Save As a new PDF file |
| `V` / `Esc` | Select / Browse / Copy text mode |
| `T` | Resizable Text Box tool |
| `P` / `H` / `E` | Pen / Smart Highlighter / Vector Eraser |
| `Delete` / `Backspace` | Delete selected text box (when not typing) |
| `Ctrl+Z` / `Ctrl+Y` | Global Undo / Redo |
| `Ctrl + Wheel` | Cursor-centered zoom (`Ctrl+-` / `Ctrl++` / `Ctrl+0`) |
| `Space + Left Drag` / `Middle Drag` | Temporary hand pan |

---

## 🛠️ Run & Build from Source (Developers)

LitePDF is built with **Python 3.10+**, **PySide6 (Qt6)**, and **PyMuPDF (`pymupdf`)**.

```powershell
cd pdf_annotator
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py sample_bilingual.pdf
```

### Build Windows Installer & Portable EXE Locally
- **Setup Installer (`LitePDF_Setup_1.2.3.exe`)**: Double-click `pdf_annotator\build_installer.bat` (builds `dist\LitePDF.exe` via PyInstaller and packages it with Inno Setup 6).
- **Portable EXE Only (`LitePDF.exe`)**: Double-click `pdf_annotator\build_exe.bat`.

---

## 📁 Repository Structure

```text
.
├── .github/workflows/build-windows.yml  # Automated CI build & GitHub Release workflow
├── AGENTS.md                            # Architecture invariants & developer handoff guide
├── DESIGN.md                            # Semantic design system specification (Light & Dark)
├── LICENSE                              # MIT License
├── README.md                            # English documentation (this file)
├── README_ZH.md                         # Simplified Chinese documentation (简体中文说明)
└── pdf_annotator/
    ├── main.py                          # Entry point, MainWindow, bilingual/theme SettingsDialog
    ├── theme.py                         # Light & Dark QSS palettes, QSettings, Windows DWM titlebar
    ├── i18n.py                          # 11-language localization table & QSettings persistence
    ├── pdf_engine.py                    # In-memory PDF loading, HiDPI LRU cache, rawdict char boxes
    ├── annotations.py                   # 72 DPI annotation dataclasses, Bezier smoothing, hit-testing
    ├── canvas_view.py                   # Virtualized scroll viewport, inline IME editor, ink/highlight
    ├── thumbnail_sidebar.py             # Resizable multi-column thumbnail sidebar & page management
    ├── persistence.py                   # Native PDF /Annots serializer & atomic auto-save manager
    ├── commands.py                      # Undo/Redo command stack (including batch eraser removal)
    ├── toolbar.py                       # Single-row toolbar, StylePopover, live theme/i18n refresh
    ├── icons.py                         # 2x HiDPI programmatic vector line-art icons
    ├── assets/                          # Multi-resolution app_icon.ico & app_icon.png
    ├── installer/LitePDF_Setup.iss      # Inno Setup 6 installer script
    ├── build_win.spec                   # PyInstaller Windows GUI spec
    ├── build_installer.bat              # One-click Windows Setup Installer build script
    ├── build_exe.bat                    # One-click portable EXE build script
    ├── requirements.txt                 # PySide6>=6.6.0, PyMuPDF>=1.24.0
    └── sample_bilingual.pdf             # Sample PDF for testing
```

---

## 🤖 AI-Assisted Development Disclosure (Google Antigravity & Gemini)

This project was designed, implemented, localized, and refined in **Google Antigravity** with assistance from **Gemini** models:

- **Transparency & Human Oversight**: Product requirements, architectural constraints, source review, and Windows verification were directed and verified by the human maintainer, with Google Antigravity and Gemini models assisting code generation, Light/Dark UI theming, 11-language localization, and build/release automation.
- **Independent Project**: LitePDF is an independent open-source project and is **not affiliated with, sponsored by, or officially endorsed by Google or Google DeepMind**. *"Google"* and *"Gemini"* are trademarks of Google LLC.
- **100% Local Offline Execution**: LitePDF runs completely locally on your Windows PC. It makes **zero** Gemini API or external network calls, requires no API key, and never uploads or transmits your PDF files.

---

## 📄 License & Privacy

- **Source Code License**: Released under the **[MIT License](LICENSE)**. Contributions, issues, and pull requests are welcome.
- **Runtime Dependencies**: Binary distributions bundle [PySide6](https://doc.qt.io/qtforpython-6/) (LGPLv3 / GPLv3 / Commercial) and [PyMuPDF](https://pymupdf.readthedocs.io/) (AGPLv3 / Commercial), which remain subject to their respective upstream licenses.
- **Privacy**: Zero telemetry, zero analytics, zero ads. UI preferences (`language` and `theme`) are stored locally via Windows user settings (`QSettings("LitePDF", "LitePDF")`).
