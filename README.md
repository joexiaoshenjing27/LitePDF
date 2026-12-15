<p align="center">
  <img src="pdf_annotator/assets/app_icon.png" width="96" height="96" alt="LitePDF Icon">
</p>

# LitePDF — Lightweight Local PDF Reader & Annotator (Windows & macOS)

**English** | [简体中文](README_ZH.md)

[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS-0078D6)](https://github.com/joexiaoshenjing27/LitePDF)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Release](https://img.shields.io/badge/Release-v1.3.2-10B981)](https://github.com/joexiaoshenjing27/LitePDF/releases/latest)
[![Languages](https://img.shields.io/badge/Languages-11%20Supported-0EA5E9)](https://github.com/joexiaoshenjing27/LitePDF)
[![Theme](https://img.shields.io/badge/Theme-Light%20%26%20Dark-6366F1)](https://github.com/joexiaoshenjing27/LitePDF)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built with](https://img.shields.io/badge/Built%20with-Google%20Antigravity%20%26%20Gemini-4285F4)](https://antigravity.google)

---

## ⬇️ Download (Windows 10/11 & macOS 12+)

👉 **[Go to the Latest Releases Download Page](https://github.com/joexiaoshenjing27/LitePDF/releases/latest)**

<p align="center">
  <a href="https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_Setup_1.3.2.exe"><img src="https://img.shields.io/badge/⬇_Windows_Installer_(Recommended)-LitePDF__Setup__1.3.2.exe-10B981?style=for-the-badge&logo=windows" alt="Download Windows Installer"></a>
  <a href="https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_1.3.2_macOS_M-Series_arm64.dmg"><img src="https://img.shields.io/badge/⬇_macOS_M--Series_(Apple_Silicon)-LitePDF__1.3.2__macOS__M--Series__arm64.dmg-111827?style=for-the-badge&logo=apple" alt="Download macOS M-Series DMG"></a>
</p>

| Platform | Package | Recommendation | What it includes |
|---|---|---|---|
| **Windows 10 / 11** | **[LitePDF_Setup_1.3.2.exe](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_Setup_1.3.2.exe)** | **Recommended (Installer)** | Standard Windows setup wizard — Start Menu & Desktop shortcuts, `.pdf` **Open With / Default App** support, clean uninstaller, and **in-place upgrades** preserving settings. |
| **Windows 10 / 11** | **[LitePDF.exe](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF.exe)** | Portable | Single standalone executable — no installation required, double-click to run directly. |
| **macOS 12–27 (M-Series / Apple Silicon)** | **[LitePDF_1.3.2_macOS_M-Series_arm64.dmg](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_1.3.2_macOS_M-Series_arm64.dmg)** | **Recommended (M1–M4+ Mac)** | Native Apple Silicon `LitePDF.app` bundle in a drag-to-Applications `.dmg` — zero Rosetta needed; Retina HiDPI, native macOS menu bar, Finder `.pdf` **Open With** / Dock drop, and trackpad pinch-to-zoom. |
| **macOS 12+ (Intel)** | **[LitePDF_1.3.2_macOS_Intel_x86_64.dmg](https://github.com/joexiaoshenjing27/LitePDF/releases/latest/download/LitePDF_1.3.2_macOS_Intel_x86_64.dmg)** | Intel Mac | Native `LitePDF.app` bundle for Intel-based Macs (also runs on Apple Silicon via Rosetta 2). |

> ✅ **End Users**: No Python or external runtime is required when using the Windows installer, portable `.exe`, or macOS `.dmg`. Simply download the installer for your OS from the [Releases page](https://github.com/joexiaoshenjing27/LitePDF/releases/latest).  
> 🍎 **macOS First Launch Note**: Because this open-source build is ad-hoc signed rather than notarized with a paid Apple Developer ID, if macOS Gatekeeper warns on first launch after dragging `LitePDF.app` to `Applications`, either open **System Settings → Privacy & Security → Open Anyway**, or run once in Terminal: `xattr -cr /Applications/LitePDF.app`.  
> ⚠️ **Note**: Do **not** download *"Source code (zip)"* unless you are a developer running or building from Python source.

---

## ✨ Key Features (100% Parity Across Windows & macOS)

- **Zero File Locks**: Reads PDF bytes completely into memory (`Path.read_bytes()` → PyMuPDF memory stream) without holding an OS file handle, ensuring seamless auto-saves across Windows and macOS.
- **Native PDF `/Annots` + Atomic Auto-Save**: Annotations (`FreeText` with CJK `china-s` support, `Ink`, `Highlight`) are saved as standard PDF annotations readable by Apple Preview, Microsoft Edge, Google Chrome, and Adobe Acrobat. Edits auto-save atomically after a 1.5-second debounce (`os.replace()`).
- **11 Popular World Languages (Live Switch in Settings)**:
  - `English`, `简体中文`, `繁體中文`, `日本語`, `한국어`, `Español`, `Français`, `Deutsch`, `Português`, `Русский`, `Italiano`
- **Light & Dark Theme Switching (Live Switch in Settings)**:
  - Switch seamlessly between **Light (*Archival Studio*)** and **Dark (*Midnight Desk*)** modes using visual workspace preview cards in **Settings** (`⚙️` / `⌘,`), updating the segmented toolbar, vector icons, popovers, scrollbars, canvas backdrop, Windows 10/11 DWM title bar, and macOS `NSWindow` (`Aqua` / `DarkAqua`) title bar immediately while keeping PDF pages crisp white.
- **Resizable Multi-Page Thumbnail Sidebar & Page Management (`Ctrl+B` / `⌘B`)**:
  - Resizable left `QSplitter` sidebar that starts in a clean single column and fluidly reflows into a multi-column thumbnail grid when dragged wider, displaying live vector annotation previews on every mini sheet via a dedicated thumbnail LRU cache.
  - Drag thumbnails directly to reorder pages, or right-click to rotate ±90° (automatically transforming 72 DPI annotations) and delete pages (with confirmation and ≥1 page guard) — all integrated with global Undo/Redo and atomic auto-save.
- **Native Desktop Ergonomics & Full Annotation Suite**:
  - Open files via `Ctrl+O` / `⌘O`, empty-state welcome card, **drag-and-drop `.pdf`**, Windows Open With, or macOS Finder Open With / Dock drop (`QFileOpenEvent`).
  - Continuous vertical scrolling with virtualized ±1 page prefetching, cursor-centered `Ctrl`/`⌘ + Wheel` zoom, and **native macOS trackpad pinch-to-zoom**.
  - Character-accurate PDF text selection & smart highlight (with horizontal strip fallback for scanned pages), resizable & draggable inline IME text boxes, smooth Bezier ballpoint pen & chisel-tip marker, object-level vector eraser, and global Undo/Redo.

---

## ⌨️ Keyboard Shortcuts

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
| `Ctrl+Z` / `Ctrl+Y` | `⌘Z` / `⇧⌘Z` | Global Undo / Redo (also supports `Ctrl+Shift+Z` / `⌘Y`) |
| `Ctrl + Wheel` | `⌘ + Scroll` / **Pinch** | Cursor-centered smooth zoom (`Ctrl`/`⌘` + `-` / `+` / `0`) |
| `Space + Left Drag` / `Middle Drag` | `Space + Drag` | Temporary hand pan |

---

## 🛠️ Run & Build from Source (Developers)

Built with **Python 3.10+**, **PySide6 (Qt6)**, and **PyMuPDF (`pymupdf`)**.

### Run Locally on Windows
```powershell
cd pdf_annotator
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py sample_bilingual.pdf
```

### Run Locally on macOS
```bash
cd pdf_annotator
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py sample_bilingual.pdf
```

### Build Installers Locally
- **Windows Installer (`LitePDF_Setup_1.3.2.exe`)**: Double-click `pdf_annotator\build_installer.bat` (builds `dist\LitePDF.exe` via PyInstaller and packages it with Inno Setup 6).
- **Windows Portable EXE (`dist\LitePDF.exe`)**: Double-click `pdf_annotator\build_exe.bat`.
- **macOS `.app` & `.dmg` (`LitePDF_1.3.2_macOS_M-Series_arm64.dmg` / `LitePDF_1.3.2_macOS_Intel_x86_64.dmg`)**:
  ```bash
  cd pdf_annotator
  .venv/bin/python -m pip install -r requirements.txt pyinstaller
  chmod +x build_mac.sh
  ./build_mac.sh
  ```

---

## 📁 Project Structure

```text
LitePDF/
├── .github/workflows/build-release.yml  # Automated Windows + macOS (arm64 & x86_64) CI & Releases
├── DESIGN.md                            # Semantic design system specification (Light & Dark tokens)
├── README.md / README_ZH.md             # English & Simplified Chinese documentation
├── LICENSE                              # MIT License
└── pdf_annotator/
    ├── main.py                          # Entry point, LitePdfApplication (QFileOpenEvent), MainWindow, macOS MenuBar, SettingsDialog
    ├── theme.py                         # Light & Dark QSS palettes, cross-platform fonts, Windows DWM & macOS NSWindow titlebar
    ├── i18n.py                          # 11-language dictionary, macOS ⌘ symbol formatter & QSettings persistence
    ├── pdf_engine.py                    # In-memory PDF loading, HiDPI LRU render cache, thumbnail cache, char-level index
    ├── annotations.py                   # 72 DPI annotation dataclasses, Bezier smoothing & hit-testing
    ├── canvas_view.py                   # Virtualized viewport, trackpad pinch-zoom, inline IME textbox, ink & smart highlight
    ├── thumbnail_sidebar.py             # Resizable multi-column thumbnail grid with live annotations & page management
    ├── persistence.py                   # Native PDF /Annots serializer & 1.5s atomic auto-save
    ├── commands.py                      # Global Undo/Redo command stack (including batch eraser & page ops)
    ├── toolbar.py                       # Single-row toolbar, style popover, live theme & language refresh
    ├── icons.py                         # 2x HiDPI programmatic vector line-art icons
    ├── assets/                          # Multi-resolution app_icon.ico, Retina app_icon.icns & app_icon.png
    ├── installer/LitePDF_Setup.iss      # Inno Setup 6 Windows installer script
    ├── build_win.spec / build_mac.spec  # PyInstaller Windows EXE & macOS .app bundle specs
    ├── build_installer.bat / build_exe.bat # Windows one-click build scripts
    ├── build_mac.sh                     # macOS one-click .app + ad-hoc codesign + .dmg build script
    ├── requirements.txt                 # PySide6>=6.6.0, PyMuPDF>=1.24.0
    └── sample_bilingual.pdf             # Bilingual Chinese/English sample PDF
```

---

## 🤖 AI-Assisted Development Disclosure (Google Antigravity & Gemini)

This project was designed, built, localized, and documented with assistance from **Google Antigravity** and **Gemini** models:

- **Transparency & Human Oversight**: Product requirements, architectural constraints, source review, and verification were directed and verified by the human maintainer, with Google Antigravity and Gemini models assisting code generation, Light/Dark UI theming, 11-language localization, macOS port, and cross-platform CI/release automation.
- **No Affiliation or Endorsement**: LitePDF is an independent open-source project and is **not affiliated with, sponsored by, or endorsed by Google or Google DeepMind**. "Google" and "Gemini" are trademarks of Google LLC.
- **100% Local Offline Execution**: LitePDF runs completely locally on your Windows or macOS computer. It makes **zero** Gemini API or external network calls, requires no API key, and never uploads or transmits your PDF files.

---

## 📄 License & Privacy

- **Source Code License**: Released under the **[MIT License](LICENSE)**. Contributions, issues, and pull requests are welcome.
- **Third-Party Dependencies**: Pre-built binaries bundle [PySide6](https://doc.qt.io/qtforpython-6/) (LGPLv3 / GPLv3 / Commercial) and [PyMuPDF](https://pymupdf.readthedocs.io/) (AGPLv3 / Commercial). Please review their respective licenses when redistributing binaries.
- **Privacy**: Zero telemetry, zero analytics, zero ads. UI preferences (`language`, `theme`, and `sidebar`) are stored locally via OS user settings (`QSettings("LitePDF", "LitePDF")`).
