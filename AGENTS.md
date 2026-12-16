# LitePDF — Project Handoff & Engineering Rules (for Antigravity)

This repository contains **LitePDF**, a lightweight, high-performance local Windows & macOS PDF reader and annotator built with **Python 3.10+**, **PySide6 (Qt6)**, and **PyMuPDF (`pymupdf`)**.

## 1. Non-Negotiable Engineering Constraints
Always preserve these core architectural invariants when modifying or extending the codebase:

1. **Locked Tech Stack**: Python 3.10+, PySide6 (Qt6), PyMuPDF (`import pymupdf as fitz`). Do NOT introduce Tkinter, Electron, or browser-based PDF engines.
2. **Zero Windows File Locks**: Opening a PDF must read all bytes into memory first (`Path.read_bytes()` → `fitz.open(stream=data, filetype="pdf")`) and never keep an OS file handle open on the source `.pdf`. Otherwise Windows auto-save will fail with `PermissionError`.
3. **Single Source of Truth Coordinates**: All annotation geometry (`FreeTextAnnotation`, `InkAnnotation`, `HighlightAnnotation`) MUST be stored strictly in **72 DPI PDF logical page points**. Convert dynamically to/from Qt viewport pixels using `zoom` and `devicePixelRatio` only at paint/input time.
4. **Virtualized Rendering + LRU Cache**: Continuous vertical scroll renders only visible pages ±1 prefetch buffer into an `OrderedDict` LRU cache (default 12 pages / 150 MB cap), with 80ms zoom debounce and base page rendering set to `annots=False` (preventing ghosting over live Qt vector annotations).
5. **Native PDF `/Annots` + Atomic Auto-Save**: Annotations serialize bidirectionally to standard ISO 32000-1 PDF `/Annots` (`FreeText` with normalized `[0 0 w h]` `/AP/N` + embedded subsetted TrueType CJK/Unicode font + no spurious `/CL`, `Ink`, `Highlight`, all rotation/CropBox-aware) so they render reliably in Canvas DocViewer, PDF.js, Edge, Chrome, Preview, and Adobe Acrobat; an optional **Export Flattened PDF** (`Ctrl+Shift+E`) bakes annotations into page content for strict previewers. Modifications trigger a **1.5s debounce** that writes & verifies `.<filename>.tmp` before swapping via `os.replace()`. Window close and file switch force-flush pending edits.

## 2. Module Map (`pdf_annotator/`)

| File | Responsibility |
| :--- | :--- |
| `main.py` | Entry point, `LitePdfApplication` (macOS `QFileOpenEvent` Finder/Dock open), `MainWindow` (with native macOS `QMenuBar`), `SettingsDialog` (live 11-language & Light/Dark theme switcher), global shortcuts (`Ctrl` / `⌘`), Windows `AppUserModelID`, close-flush. |
| `pdf_engine.py` | In-memory PDF loading, HiDPI LRU bitmap cache (`annots=False`), cached `words` and `rawdict` character boxes (`get_page_chars`). |
| `annotations.py` | 72 DPI annotation dataclasses, `AnnotationStore`, `ToolSettings` (independent color/width per tool), quadratic Bezier smoothing, character-accurate text selection & smart highlight (with scanned-page horizontal fallback), object hit-testing. |
| `commands.py` | Global `UndoManager` (`Ctrl+Z` / `Ctrl+Y`) including atomic `BatchRemoveAnnotationsCommand` for eraser swipes. |
| `persistence.py` | `PdfAnnotationSerializer` (native `/Annots` + `lpdf:` metadata in `/Subject`) and `AutoSaveManager` (1.5s debounce, `save_now`, `save_as`). |
| `canvas_view.py` | `PdfCanvasView(QAbstractScrollArea)` & `InlineTextEditor(QTextEdit)` (IME-friendly). Handles continuous scroll, cursor-centered `Ctrl+Wheel` zoom, `Space+Drag` / Middle-drag pan, default-mode char text selection & `Ctrl+C`/right-click Copy, draggable/resizable textboxes, live style updates, ink drawing, highlight, and vector eraser. |
| `thumbnail_sidebar.py` | Resizable, virtualized multi-page thumbnail sidebar (`ThumbnailSidebar` & `ThumbnailGridView`) with responsive 1-to-N column grid reflow, live vector annotation overlays, drag-to-reorder insertion bar, and right-click rotate/delete menu. |
| `toolbar.py` | Minimalist single-row toolbar (`Open`, `Save As`, Undo/Redo, `Select`, `Text`, unified `Draw ▾` menu containing `Pen / Marker / Highlight / Eraser`, `Style ▾`, zoom controls, page jump, save status badge, `Settings` gear) with live `retranslate_ui()` and `refresh_theme()`. |
| `theme.py` | Light & Dark theme palettes, QSS stylesheet builder, cross-platform UI/CJK font resolvers, `QSettings` persistence (`ui/theme`), Windows 10/11 DWM & macOS `NSWindow` titlebar dark mode support. |
| `icons.py` | 2x HiDPI programmatic vector line-art icons synced with active theme stroke colors (no external icon font dependency). |
| `i18n.py` | 11 popular world languages (`en`, `zh`, `zh_TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`, `it`) and `QSettings("LitePDF", "LitePDF")` persistence. |
| `assets/` | Multi-resolution `app_icon.ico` (16–256px), Retina `app_icon.icns` (16–1024px), and `app_icon.png` (512px). |
| `build_win.spec` / `build_mac.spec` | PyInstaller specs for Windows windowed `.exe` and macOS `LitePDF.app` bundle (with `.pdf` `CFBundleDocumentTypes` & Retina `Info.plist`). |
| `installer/LitePDF_Setup.iss` | Inno Setup 6 script: Start Menu shortcut, Uninstaller, `.pdf` Open With / Default App registry keys. |
| `build_installer.bat` / `build_exe.bat` | Pure ASCII + CRLF Windows one-click build scripts (flat `goto` flow; never put `%ProgramFiles(x86)%` inside parenthesized `if (...)` blocks). |
| `build_mac.sh` | Pure LF macOS one-click build script: builds `app_icon.icns`, `LitePDF.app`, ad-hoc `codesign`, and drag-to-Applications `.dmg`. |

## 3. Implemented Features & Known Gotchas
- **Text Box**: Default font size `10pt` (adjustable `8pt–28pt`), color & font size editable both during typing and after committing (select box → `Style ▾`), draggable in both `Select` and `Text` modes, `Backspace` / `Delete` deletes selected box when not typing (toolbar buttons use `NoFocus` so they never steal keyboard focus).
- **Smart Highlight**: Uses `rawdict` per-character coordinates (`compute_char_smart_highlight`) matching default text selection 1:1; falls back to horizontal strip on scanned/image pages.
- **Smart `Ctrl+S`**: Immediately saves when dirty; opens `Save As` when already saved. `Ctrl+Shift+S` always opens `Save As`.
- **Packaging Gotcha**: Always keep `.bat` and `.iss` files pure ASCII with Windows CRLF (`\r\n`), and avoid parenthesized `if (...)` blocks in `.bat` files because `C:\Program Files (x86)` breaks `cmd.exe` block parsing. Always keep `build_mac.sh` in Unix LF (`\n`).

## 4. Local Development & Build Commands (Windows & macOS)

```powershell
# Run from source (Windows)
cd pdf_annotator
pip install -r requirements.txt
python main.py sample_bilingual.pdf

# Build standalone EXE + Windows Setup Installer (outputs installer_output\LitePDF_Setup_1.3.3.exe)
.\build_installer.bat

# Build native macOS .app + .dmg (on macOS 12+ Apple Silicon or Intel)
# cd pdf_annotator && chmod +x build_mac.sh && ./build_mac.sh
```

## 5. Release & Local Auto-Install Rule (Mandatory)
- **Active Release Platform Policy (Windows-Only)**: Per user request, macOS release builds are **paused** for now. GitHub Actions (`.github/workflows/build-release.yml`) builds and publishes **Windows (`LitePDF_Setup_X.Y.Z.exe` + `LitePDF.exe`) only** unless the user explicitly asks to resume macOS builds.
- **Design System Source of Truth**: Keep [DESIGN.md](DESIGN.md) synchronized with `pdf_annotator/theme.py`, `toolbar.py`, `canvas_view.py`, `main.py`, and `icons.py` whenever UI tokens or components change.
- **Automatic Local Installation After Every Update**: Whenever LitePDF is updated and released (`vX.Y.Z`), automatically install the newly built `LitePDF_Setup_X.Y.Z.exe` onto this Windows PC immediately after the GitHub Release build finishes (or after a local `iscc` build if installed):
  1. Download `LitePDF_Setup_X.Y.Z.exe` from GitHub Releases into a temporary/scratch directory (`gh release download vX.Y.Z -p "LitePDF_Setup_*.exe" --clobber`) so the repository stays clean.
  2. Run Inno Setup silent per-user in-place upgrade (zero UAC prompt, preserves `QSettings("LitePDF", "LitePDF")` preferences, and closes any running instance safely):
     ```powershell
     Start-Process -FilePath "<installer_path>" -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART","/CLOSEAPPLICATIONS","/CURRENTUSER" -Wait -PassThru
     ```
  3. Always keep `AppId={{8F93B5C1-4D2A-4B9E-A3E1-7C1D8F2E4A10}}` unchanged in `pdf_annotator/installer/LitePDF_Setup.iss`.
  4. Verify `ExitCode == 0`, confirm `HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F93B5C1-4D2A-4B9E-A3E1-7C1D8F2E4A10}_is1` reports `DisplayVersion = X.Y.Z`, and smoke-verify the installed `LitePDF.exe`.
