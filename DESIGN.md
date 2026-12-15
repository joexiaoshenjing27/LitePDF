# Design System Specification: LitePDF
**Project ID:** Local Desktop Design System (LitePDF v1.3.2 · PySide6 / Qt6 · Windows & macOS · Unslopped Editorial Specification)

> *Note: LitePDF is a native desktop application for Windows and macOS built with Python 3.10+, PySide6 (Qt6), and PyMuPDF. This semantic design system serves as the repository's visual source of truth, grounded in Damir Sokolovsky's `unslop` craft principles: quiet chrome, a strict 4px spacing grid, exact nested radii (`12 / 8 / 6 / 4`), tabular monospace numerals, and content-first archival paper fidelity.*

---

## 1. Direction, Visual Theme & Atmosphere

* **Product:** Local-first PDF reader and native `/Annots` annotator for Windows and macOS that keeps files unlocked and saves atomically.
* **Character:** Quiet, tactile, editorial.
* **World:** Drafting desk and archival paper — warm stone/vellum mat (`#ECEBE7`) in Light mode, matte graphite desk (`#131315`) in Dark mode, pure-white paper sheets (`#FFFFFF`), drafting cobalt ink (`#005EC4`), and translucent highlighter wash.
* **Focal Moments:**
  1. **The Crisp White PDF Sheet** on the main canvas and thumbnail contact sheet, carrying live highlights, Bezier ink strokes, and bilingual text boxes as the only vivid color on screen.
  2. **The Empty-State Archival Sheet Vignette** — a miniature stacked PDF page with crimson bookmark ribbon, ruled editorial text lines, translucent golden highlight wash, and drafting cobalt margin mark inside a recessed desk tray, paired with tactile hardware keycaps (`Ctrl` `O` / `⌘` `O`).
* **Signature Detail:** A quiet **6px live status dot + muted text** for auto-save state (zero loud colored pills) combined with **tabular monospace numerals** across zoom, page indicators, stroke width, sidebar counts, and keycaps.

---

## 2. Color Palette & Roles

### Light Mode — *Archival Stone & Paper*
* **Archival Stone Desk (`#ECEBE7`):** Warm-neutral reading desk behind PDF pages, creating crisp figure-ground contrast with pure white paper without reading yellow or brown.
* **Vellum Toolbar Chrome (`#FAF9F7`):** Quiet paper-tinted top toolbar (`48px`), Settings section cards, and empty-state card surface.
* **Contact Sheet Sidebar (`#F4F3F0`):** Subtle recessed tone for the multi-page thumbnail sidebar and dialog backdrop.
* **Archival Paper White (`#FFFFFF`):** Unconditional pure white reserved strictly for PDF pages, active segmented tool buttons, inputs, and floating popovers.
* **Stone Hairline Borders (`#E2E0DA` / `#DFDDD7` / `#D5D3CC`):** Quiet 1px structural dividers separating toolbar, sidebar, cards, and pages.
* **Ink Charcoal (`#1C1B1A`):** Primary body copy, titles, and active controls (`#262523` for 1.5px vector icon strokes).
* **Archival Slate (`#605E5A`):** Secondary hints, muted icons, metadata, and section labels (`#A8A59E` for disabled controls).
* **Drafting Cobalt (`#005EC4` / hover `#004DA3` / tint `#EBF3FC`):** Single chrome accent (`6.3:1` contrast with `#FFFFFF` text) used sparingly for the primary Open CTA, active tool/page selection, focus rings, and drag-drop frames.

### Dark Mode — *Matte Graphite Desk*
* **Matte Graphite Desk (`#131315`):** Deep dark viewport background; depth comes from surface steps and quiet hairlines rather than heavy black drop shadows.
* **Graphite Sidebar (`#18181B`):** Step +1 surface for the thumbnail sidebar and Settings dialog backdrop.
* **Graphite Chrome (`#1C1C20`):** Step +2 surface for the top toolbar (`48px`) and empty-state card (paired with Windows 10/11 DWM immersive dark titlebar and macOS `NSAppearanceNameDarkAqua`).
* **Elevated Panel Slate (`#222227` / `#1F1F24`):** Step +3 surface for floating style popovers, context menus, and Settings section cards.
* **Graphite Hairlines (`#2A2A30` / `#2C2C33` / `#34343C`):** Crisp 1px structural borders separating dark surfaces cleanly.
* **Keycap Charcoal (`#25252B`):** Tactile keycap fill (`Ctrl`, `O`, `⌘`).
* **Bright Ink White (`#F4F4F5`) & Cool Slate (`#9A9AA3`):** Primary and secondary text roles (`#E4E4E7` icon strokes, `#5C5C66` disabled).
* **Luminous Cobalt (`#4DA3FF` / hover `#6BB3FF` / tint `#1A293D`):** Single dark-mode chrome accent paired with `#0B111A` text (`8.1:1` contrast). On-paper selections and inline editors stay anchored to **Drafting Cobalt (`#005EC4`)** for AA legibility on pure white PDF pages.

### Quiet Semantic Status Dots (6px Vector Dot — No Colored Pill Fill)
* **Saved:** `#15803D` (Light) / `#4ADE80` (Dark) dot + muted secondary text.
* **Saving:** `#B45309` (Light) / `#FBBF24` (Dark) dot + primary text.
* **Save Failed:** `#B91C1C` (Light) / `#F87171` (Dark) dot + crimson hairline border (clickable retry).

### Document Annotation Ink Palette (72 DPI Native `/Annots`)
* **Obsidian Ink (`#111827`)** · **Editorial Red (`#EF4444`)** · **Cobalt Blue (`#2563EB`)** · **Forest Green (`#16A34A`)** · **Highlighter Gold (`#FACC15`)**

---

## 3. Typography & Tabular Figures

* **Primary UI Font Stack:** `Segoe UI Variable Text` (fallback `Segoe UI`) at `9.5pt` on Windows; native `.AppleSystemUIFont` (`SF Pro`) at `13.0pt` on macOS.
* **Tabular Monospace Font Stack:** `Cascadia Mono` / `Consolas` on Windows, `SF Mono` / `Menlo` on macOS — applied consistently to `#ZoomCombo`, `#PageInput`, `#MonoLabel` (`/ N`, stroke width), `#SidebarCountPill`, `#VersionPill`, thumbnail page numbers, and empty-state keycaps.
* **Document Annotation Font:** `Microsoft YaHei` (Windows) / `PingFang SC` (macOS) for in-place `FreeText` annotations (`8pt–28pt`, default `10pt`), paired with native PDF `china-s` serialization across Preview, Edge, Chrome, and Acrobat.
* **Disciplined Weight Scale:** `400` (body/controls/meta), `500` (active controls, buttons, section titles), `600` (primary headings only). Sentence case throughout; zero italic emphasis; zero exclamation marks or ASCII `...` ellipses.

---

## 4. 4px Spacing Grid & Nested Radius Ladder

* **4px Spacing Scale:** Toolbar `48px` tall (`12px` horizontal, `8px` vertical padding), standard controls `32px` tall, segmented buttons `28px` tall inside `2px` tray padding; sidebar header `36px` tall (`16px` horizontal padding), thumbnail grid `16px` outer padding & `12px` gaps; Settings dialog `416px` wide, `20px` outer padding, `16px` section spacing and card padding, `12px` inner spacing.
* **Strict Nested Radii (`outer - padding = inner`, min `4px`):**
  * **12px:** Cards, `#StylePopover`, `#SettingsSection`, drag banner, empty-state card.
  * **8px:** `#ToolSegmentedControl`, `#ThemeCard`, `QMenu`, `QComboBox` popup, thumbnail selection halo, empty-state desk tray.
  * **6px:** Toolbar buttons, segmented inner buttons (`8 - 2 = 6`), inputs, combo boxes, primary buttons.
  * **4px:** `QMenu::item` (`8 - 4 = 4`), keycaps, active thumbnail page numbers, `ThemePreviewCard` inner preview, scrollbars.
* **Unified 1.5px Vector Icon Set:** Every icon in `icons.py` is drawn on a `24 × 24` HiDPI 2x grid with a uniform `1.5px` round-cap stroke (including the geometric vector `T` text tool glyph), synced to the active theme text role.

---

## 5. Layout Principles & Architectural Invariants

* **Quiet Single-Row Chrome (`48px`):** Leading sidebar toggle (`Ctrl+B` / `⌘B`), File group, History group, central Tool Segmented Control + Style button, Zoom cluster, Page indicator, trailing live status dot, and Settings gear. Verified `< 1200px` across all 11 languages.
* **Virtualized Multi-Column Thumbnail Sidebar:** Left `QSplitter` (`212px` default, `168–580px`) reflowing cleanly from 1 to N columns with right-aligned mono page count, live vector annotation overlays, drag-to-reorder insertion bar, and right-click rotate/delete menu.
* **Single Source of Truth Geometry:** All annotation coordinates remain strictly in `72 DPI` PDF logical page points, projected dynamically to Qt viewport pixels for razor-sharp rendering on Windows HiDPI (`100%–200%+`) and macOS Retina (`2x`).
