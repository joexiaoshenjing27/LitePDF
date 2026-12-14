# Design System: LitePDF
**Project ID:** Local Desktop Design System (LitePDF v1.3.0 · PySide6 / Qt6 · Windows & macOS · Stitch-Ready Specification)

> *Note: LitePDF is a native desktop application for Windows and macOS built with Python 3.10+, PySide6 (Qt6), and PyMuPDF rather than a remote Stitch cloud project. This semantic design system is synthesized directly from LitePDF's live design tokens and serves both as the repository's visual source of truth and as a Stitch-ready specification for generating consistent future screens, dialogs, and companion surfaces.*

---

## 1. Visual Theme & Atmosphere

LitePDF embodies a **Quiet Productivity** aesthetic calibrated to Apple Human Interface Guidelines—calm, archival, tactile, and fiercely content-first. Because readers spend hours immersed in dense text, diagrams, and handwritten notes, the surrounding chrome intentionally recedes so the PDF page always commands primary visual weight.

* **Light Mode — Archival Studio:** A serene, sunlit drafting-table atmosphere built on soft cool-neutral fog surfaces rather than stark clinical white. Subtle tonal shifts separate the recessed reading desk from the bright porcelain toolbar and crisp floating paper sheets, reducing eye fatigue during extended daytime reading.
* **Dark Mode — Midnight Desk:** A disciplined, strictly neutral charcoal environment with zero muddy blue-gray cast. Engineered for prolonged low-light study, it pairs deep matte desk tones with crisp snow typography and luminous sky-cobalt accents—while **intentionally keeping PDF paper pure archival white (`#FFFFFF`)** so printed color fidelity, charts, and typography never invert or distort.
* **Content-First Visual Restraint:** Toolbar controls sit borderless at rest and reveal quiet translucent washes only on hover or press. Only a single primary accent call-to-action appears per view, preventing visual competition with the user's own colorful annotations.
* **Depth & Elevation Philosophy:** Hierarchy is communicated through three deliberate spatial strata rather than heavy bevels or drop-shadow clutter:
  1. **Recessed Desk Plane:** The continuous-scroll canvas backdrop and recessed control wells (`ToolSegmentedControl`, `PagePill`) sit at the lowest visual elevation.
  2. **Grounded Chrome & Cards:** The top toolbar, grouped Settings sections, and active segmented pills rest one layer higher, defined by crisp hairline borders (`1px`) and clean tonal contrast.
  3. **Elevated Paper & Floating Overlays:** PDF pages and the empty-state welcome card float gently above the desk on whisper-soft **3-layer diffused shadows** (ambient halo + outer diffused + contact shadow; subtle cool-slate in Light Mode, denser neutral in Dark Mode). The frameless Style Popover sits at the highest layer with a soft diffused drop shadow (`22px` blur radius, `6px` vertical offset) so it feels effortlessly detached from the toolbar.

---

## 2. Color Palette & Roles

Every color token is chosen semantically and verified to meet or exceed WCAG AA contrast (`>= 4.5:1`; all 20 audited UI pairs span `4.92:1` to `16.28:1`).

### Light Mode — Archival Studio
* **Studio Fog Desk (`#EAEBEF`):** Primary recessed canvas backdrop behind PDF pages; provides gentle separation from white paper without harsh contrast.
* **Porcelain Mist (`#FBFBFD`):** Top toolbar surface; bright and airy so chrome feels weightless above the document.
* **Soft Alabaster (`#F5F5F7`):** Settings modal dialog backdrop and left Thumbnail Sidebar surface (`#ThumbnailSidebar`), providing subtle tonal separation from the `#EAEBEF` desk and `#FBFBFD` toolbar via a crisp `1px` `#E2E4E9` hairline splitter.
* **Pure Archival White (`#FFFFFF`):** Elevated surface for PDF paper sheets, grouped Settings cards, active segmented control pills, the Style pill, floating popovers, inputs, dropdown menus, tooltips, and the empty-state welcome card.
* **Whisper Slate (`#F9FAFB`):** Quiet resting fill for unselected theme preview cards.
* **Cool Pebble Well (`#ECEEF2`):** Recessed track for the segmented tool switcher, cohesive page-jump capsule, and idle save-status pill.
* **Crisp Cloud Hover (`#F3F4F6`):** Tactile hover state for secondary buttons and the toolbar Style pill.
* **Structural Hairlines (`#E2E4E9`, `#DCDFE6`, `#DFE2E8`, `#D5D9E2`, `#D6D9E0`, `#CBD5E1`):** Calibrated `1px` borders across layers—Hairline Mist (`#E2E4E9`) for toolbar bottom edge, dividers, and Settings cards; Delicate Perimeter (`#DCDFE6`) for empty-state card, popovers, and menus; Recessed Rim (`#DFE2E8`) for segmented wells and slider grooves; Control Outline (`#D5D9E2`) for buttons, inputs, and active segmented pills; Page Edge (`#D6D9E0`) for paper edges; Swatch Ring (`#CBD5E1`) for unselected color dots.
* **Carbon Ink (`#1D1D1F`):** High-legibility primary typography, empty-state heading, and `2x` HiDPI vector icon strokes.
* **Graphite Muted (`#5C5C66`):** Secondary labels, Settings section titles, empty-state guidance copy, page total counter, and inactive tool icons.
* **Disabled Silver (`#9CA3AF`):** Softly recessed label and icon tone for disabled controls.
* **Studio Cobalt (`#0066CC`):** Primary interactive accent for primary CTA fills, active segmented tool icons/labels, keyboard focus rings, slider progress tracks, active color swatch rings, and selected theme preview borders.
* **Deepened Cobalt (`#0055B3`):** Hover state for primary cobalt buttons, providing clear tactile feedback.
* **Sky Tint Wash (`#E8F2FF`) & Active Toggle Rim (`#BFD9F8`):** Airy tinted background for selected popover sub-tools, hovered menu items, the checked theme preview card, active thumbnail card halo, and checked `#SidebarToggle` toolbar button.
* **Whisper Slate Shadows (`rgba(15, 23, 42, 0.027)` ambient / `rgba(15, 23, 42, 0.055)` outer / `rgba(15, 23, 42, 0.094)` inner):** Three-layer diffused shadows anchoring PDF sheets and the empty-state card to the desk without hard stepped edges.

### Dark Mode — Midnight Desk
* **Obsidian Desk (`#141416`):** Deep neutral matte canvas backdrop engineered to eliminate glare during night reading.
* **Deep Slate Well (`#151518`):** Recessed track behind the dark segmented tool control and page-jump capsule.
* **Graphite Chrome (`#1E1E22`):** Grounded surface for the top toolbar, Settings dialog backdrop, and empty-state welcome card (paired with Windows 10/11 DWM immersive dark native titlebar and macOS `NSAppearanceNameDarkAqua` window appearance).
* **Elevated Charcoal (`#242429`):** Raised surface for Settings grouped cards, the Style pill, Floating Style Popover, dropdown menus, and tooltips.
* **Raised Pewter (`#2E2E36`):** Elevated fill for the active segmented control pill and idle save-status badge.
* **Button Graphite (`#2A2A32`) & Hover Slate (`#34343E`):** Resting and hover fills for standard push buttons.
* **Input Obsidian (`#18181C`):** Recessed surface for text inputs, combo boxes, and the dark Thumbnail Sidebar (`#ThumbnailSidebar`, separated from `#141416` desk by a `1px` `#2E2E34` hairline splitter).
* **Resting Card Charcoal (`#1C1C20`) & Keycap Chip Charcoal (`#26262C`):** Quiet fills for unselected theme preview cards and recessed shortcut/version pills (`#VersionPill`, empty-state `Ctrl+O · .pdf` chip).
* **Charcoal Hairlines (`#2E2E34`, `#2A2A30`, `#32323A`, `#34343C`, `#36363E`, `#3A3A44`, `#3E3E48`, `#484852`):** Layered `1px` neutral dark dividers that define component boundaries without harsh white lines.
* **Crisp Snow (`#F5F5F7`):** Primary typography, empty-state heading, and dark-mode vector icon strokes.
* **Silver Mist (`#A1A1AA`):** Secondary labels, section headers, empty-state hints, and muted inactive tool icons.
* **Muted Slate (`#63636E`):** Disabled toolbar actions and inactive controls.
* **Luminous Sky Cobalt (`#409CFF`) & Brightened Sky Hover (`#5EACFF`):** High-visibility dark-mode accent for primary CTA fills, focus rings, slider tracks, and checked theme preview card borders.
* **Deep Obsidian Ink (`#0B111A`):** High-contrast dark ink placed directly atop Luminous Sky Cobalt (`#409CFF`) primary buttons and active menu selections—deliberately chosen over white text to achieve a `6.69:1` WCAG AA contrast ratio.
* **Electric Ice Cyan (`#5AC8FA`):** Crisp luminous tint for active tool icons and labels inside dark segmented controls and popover sub-tools.
* **Midnight Blue Wash (`#1A2B40`) & Active Toggle Rim (`#2E4B70`):** Subtle deep-blue selection surface for checked theme preview cards, active popover sub-tool tiles, active thumbnail card halo, and checked `#SidebarToggle` toolbar button.
* **Pure Archival Paper (`#FFFFFF`, invariant) & On-Paper Accent (`#0066CC`, invariant):** PDF sheets remain untouched pure white in Dark Mode, grounded by 3-layer neutral shadows (`rgba(0, 0, 0, 0.216)` ambient / `rgba(0, 0, 0, 0.43)` outer / `rgba(0, 0, 0, 0.65)` inner). Interactive selection chrome resting directly on white paper (`InlineTextEditor` border, selected textbox dashed outline, resize handles) intentionally retains Studio Cobalt (`#0066CC`, `5.73:1` WCAG AA contrast on white) across both themes.

### Semantic Save-Status Badge Palette
All auto-save states use a leading status dot (`● `) inside a soft capsule so state is communicated through both shape/label and color:
* **Idle:** Slate Ink (`#4B5563`) on Cool Pebble (`#ECEEF2`) in Light Mode · Mist Gray (`#D1D5DB`) on Raised Pewter (`#2E2E36`) in Dark Mode.
* **Saved:** Deep Forest (`#065F46`) on Mint Dew (`#D1FAE5`) in Light Mode · Luminous Mint (`#6EE7B7`) on Deep Pine (`#064E3B`) in Dark Mode.
* **Saving (1.5s debounce / writing):** Warm Ochre (`#92400E`) on Soft Butter (`#FEF3C7`) in Light Mode · Sunlit Amber (`#FCD34D`) on Burnished Umber (`#78350F`) in Dark Mode.
* **Error (clickable retry trigger):** Crimson Ink (`#991B1B`) on Rose Blush (`#FEE2E2`) in Light Mode · Soft Coral (`#FCA5A5`) on Deep Burgundy (`#7F1D1D`) in Dark Mode.

### Annotation Ink & Document Overlay Palette
* **Ink Charcoal (`#111827`):** Default FreeText annotation ink and dark freehand stroke preset.
* **Editorial Red (`#EF4444`):** Default Ballpoint Pen ink for clear markups and corrections.
* **Royal Cobalt (`#2563EB`):** Reserved for Blue annotation ink presets (default Chisel Marker ink and Blue pen/text swatch). On-paper UI selection chrome—native PDF text selection (`rgba(0, 102, 204, 0.27)`), active FreeText editor border, selected textbox dashed frame, and resize handles—uses Studio Cobalt (`#0066CC`) so UI chrome stays distinct from user ink.
* **Leaf Green (`#16A34A`):** Positive markup and secondary differentiation ink preset.
* **Canary Yellow (`#FACC15`):** Default Smart Highlight color (rendered at `38%` opacity over text; Marker strokes render at `45%` opacity).
* **Destructive Eraser Preview (`#DC2626`):** Dashed crimson hover border paired with a translucent red warning wash (`rgba(239, 68, 68, 0.49)` on highlights / `rgba(254, 226, 226, 0.67)` on textboxes) so users clearly see which annotation object will be erased before releasing the stroke.

### Brand Icon Palette
Sampled directly from the unified Apple-HIG squircle icon (`app_icon.png` / `app_icon.ico`):
* **Squircle Backdrop Gradient:** Vertical transition from Luminous Azure Cobalt (`#127CE3`) at top to Deep Studio Cobalt (`#0054AF`) at bottom.
* **Archival Document Sheet (`#F9FBFD`):** Soft luminous off-white folded sheet floating inside the squircle.
* **Editorial Vermilion Ribbon (`#EE3A2E`):** Iconic top-left bookmark accent signaling PDF reading heritage.
* **Sunlit Canary Highlight (`#FFD60A`):** Vibrant horizontal highlight stripe across the page.
* **Obsidian Graphite Stylus (`#131317`):** Angled precision pen signifying native annotation capability.

---

## 3. Typography Rules

Typography prioritizes crisp native OS rendering (Windows DirectWrite and macOS CoreText), clean scannability across compact toolbars, and seamless multilingual harmony across all 11 supported languages (`en`, `zh`, `zh_TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`, `it`).

* **Primary UI Font Stack:** `Segoe UI Variable Text` on Windows 11 (falling back to `Segoe UI`) at `9.5pt`, and native macOS System Font (`.AppleSystemUIFont` / `SF Pro Text`) at `13.0pt` (calibrated for macOS 72-DPI point scaling), so Latin, Cyrillic, and CJK UI labels render with balanced optical weight and tight vertical rhythm across both platforms.
* **Document Annotation Font:** `Microsoft YaHei` on Windows and `PingFang SC` (falling back to `Hiragino Sans GB` / `STHeiti`) on macOS for in-place `FreeText` canvas annotations (`8pt` to `28pt`, default `10pt`, scaled dynamically by viewport `zoom`), paired with native PDF `china-s` serialization so bilingual Chinese/English notes remain faithful in Preview, Edge, Chrome, and Adobe Acrobat.
* **Scale & Weight Hierarchy:**
  * **Empty-State Brand Title:** `17px`, Semi-Bold (`600`), centered—establishes calm identity on launch without oversized marketing chrome.
  * **Standard Controls & Body Labels:** `13px`, Regular (`400`) across toolbar buttons, inputs, dropdowns, and dialog labels; elevates to Semi-Bold (`600`) for active segmented tools and primary CTA buttons to reinforce current mode at a glance.
  * **Micro-Labels, Section Headers, Badges & Tooltips:** `12px`—Medium (`500`) for save-status badges and resting theme card captions; Semi-Bold (`600`) for grouped Settings section headers (`#SettingsSectionTitle`) and checked theme card captions.
* **Multilingual Compactness:** Labels are kept concise and single-line so the entire top toolbar fits comfortably inside a `1200px` window even at the widest localized expansion (verified at `1139px` worst-case for Spanish `es:eraser`).

---

## 4. Component Stylings

* **Buttons:**
  * **Toolbar Ghost Buttons:** Borderless at rest with subtly rounded corners (`7px`), uniform `30px` height (`30 × 30px` square for icon-only actions), and `4px × 6px` padding. Hover reveals a whisper-soft translucent wash (`rgba(0, 0, 0, 0.055)` Light / `rgba(255, 255, 255, 0.08)` Dark) deepening slightly on press (`0.095` / `0.13`). All toolbar buttons use `NoFocus` so clicking tools never steals single-key canvas shortcuts.
  * **Primary CTA Buttons (`#PrimaryButton` & Empty-State Open CTA):** Gently rounded rectangles (`8px` radius), Semi-Bold (`600`) label, `6px × 18px` padding (`34px` height on the empty-state CTA), filled in Studio Cobalt (`#0066CC` with `#FFFFFF` text) in Light Mode and Luminous Sky Cobalt (`#409CFF` with `#0B111A` dark ink) in Dark Mode.
  * **Secondary Buttons & Style Pill (`#StyleButton`):** Gently rounded corners (`8px`) with a crisp `1px` hairline outline and elevated surface fill; the Style pill displays a live `15px` circular color swatch dot alongside the active `pt`/`px` readout and dropdown chevron (`▾`).
* **Cards/Containers:**
  * **Grouped Settings Sections (`#SettingsSection`) & Brand Header:** The `404px`-wide Settings modal opens with a compact identity header (`32 × 32px` unified squircle icon, `15px` Semi-Bold `LitePDF` title, and a `9px`-radius `#VersionPill` capsule), followed by generously rounded cards (`12px` radius, `1px` hairline border, `14px` horizontal / `12–14px` vertical inner padding) for Appearance and Language.
  * **Visual Theme Preview Cards (`ThemePreviewCard`):** Tactile checkable cards (`112px` tall, `>= 156px` wide) with comfortably rounded corners (`10px`) and `1.5px` resting border. Each card paints a live miniature LitePDF workspace (desk, mini toolbar, accent badge, and pure white PDF sheet with yellow highlight) clipped to `7px` corners above its caption. Selection highlights the card with a crisp `2px` accent border and soft tinted wash (`#E8F2FF` Light / `#1A2B40` Dark).
  * **Architectural Empty-State Card & Drag-and-Drop Overlay:** Centered elevated card (`404px × 264px`, responsive down to `280px` width) with generously rounded corners (`16px`), `1px` hairline perimeter, and 3-layer diffused shadow (`20px`/`18px`/`16px` shadow radii). Displays the `64 × 64px` unified squircle app icon, `LitePDF` title, localized hint, a single primary Open CTA (`34px` tall), and a subtle recessed `Ctrl+O · .pdf` (Windows) / `⌘O · .pdf` (macOS) shortcut capsule (`22px` tall, `6px` radius). Dragging a `.pdf` file over the empty state switches the card to a `2px` dashed accent frame with a tinted wash (`#E8F2FF` Light / `#1A2B40` Dark); dragging over an open document reveals a full-viewport translucent desk scrim, an inset `20px` dashed accent frame (`16px` radius), and a centered `64px`-tall drop confirmation banner.
  * **Floating Style Popover (`StylePopover`):** Frameless transparent shell (`336px` wide) housing a generously rounded elevated card (`12px` radius, `14px × 12px` padding, `22px` blur / `6px` Y-offset shadow). Contains a 4-column row of tall `48px` stacked icon-over-label sub-tool tiles (`Pen`, `Marker`, `Highlight`, `Eraser`, `8px` corners), five perfectly circular pill color swatches (`24 × 24px`, `12px` radius, `1.5px` resting / `2.5px` active accent border), and a labeled width/font-size slider.
* **Inputs/Forms:**
  * **Cohesive Page-Jump Capsule (`#PagePill`):** Recessed `30px`-tall container with gently rounded corners (`8px`) and `1px` rim, seamlessly uniting a borderless centered `34px`-wide numeric `#PageInput` with the muted `/ N` total page count so navigation reads as one atomic control.
  * **Dropdowns & Combo Boxes (`ChevronComboBox`):** Subtly rounded corners (`7px`), `30px` height in the toolbar (`72px` wide for Zoom presets, `22px` right padding), suppressing the native Windows arrow in favor of a crisp `1.6px` round-cap theme-synced vector chevron that shifts to the active accent color on hover or open. Opens gently rounded floating menus (`8px` radius, `4px` inner padding) with softly rounded (`5px`) highlighted rows.
  * **Inline IME Textbox Editor (`InlineTextEditor`):** Translucent archival-white overlay (`rgba(255, 255, 255, 235)`) framed by a crisp `1.5px` Studio Cobalt (`#0066CC`) border with micro-rounded corners (`3px`), auto-expanding vertically as wrapped text grows. When committed and selected, it displays a `1.25px` dashed `#0066CC` outline with two circular white resize handles (`5.5px` radius, `1.5px` `#0066CC` stroke) on the left and right edges.
* **Toolbar & Segmented Controls:**
  * **Single-Row Top Toolbar (`#TopToolBar`):** Compact `52px`-tall chrome strip anchored by a `1px` bottom hairline. Vertical hairline dividers (`1 × 20px`) cleanly separate six functional zones: Sidebar Toggle & File (`Sidebar`, `Open`, `Save As`), History (`Undo`, `Redo`), Mode & Style (`ToolSegmentedControl` + `StyleButton`), Zoom (`Out`, `Preset`, `In`, `Fit Width`, `Fit Page`), Page Navigation (`PagePill`), and trailing Status + Settings (`SaveBadge`, `Settings` gear).
  * **Multi-Page Thumbnail Sidebar (`#ThumbnailSidebar` & `QSplitter#MainSplitter`):** Resizable left pane (`168px`–`580px`, default `212px`, separated by a `1px` hairline splitter that tints to accent on hover) featuring a `34px`-tall `#SidebarHeader` (`Pages` title + `#SidebarCountPill`) above a virtualized responsive grid (`ThumbnailGridView`). Narrow widths display a clean single column; dragging wider fluidly reflows into 2–3+ columns. Each thumbnail renders a pure-white (`#FFFFFF`) mini sheet on 2-layer diffused shadows with live scaled vector annotations (`Highlight`, `Ink`, `FreeText`), a `2.5px` accent ring + accent page-number pill (`9.5px` radius) for the active page, and a `2.5px` accent insertion line with round end-dots during drag-to-reorder.
  * **Segmented Mode Switcher (`#ToolSegmentedControl`):** Recessed `32px`-tall pill track (`9px` corners, `3px` inner padding) enclosing three mutually exclusive `26px`-tall buttons (`Select`, `Text`, `Draw ▾`). The active segment elevates onto a bright contrasting surface (`#FFFFFF` Light / `#2E2E36` Dark) with `7px` corners, hairline border, Semi-Bold label, and accent-tinted icon (`#0066CC` Light / `#5AC8FA` Dark).
* **Status Badges, Sliders & Overlay Scrollbars:**
  * **Save Status Capsule (`#SaveBadge`):** Borderless pill-shaped badge (`26px` tall, `11px` radius, `4px × 10px` padding) with a leading dot (`● `) that shifts smoothly across Idle, Saving, Saved, and clickable Error states.
  * **Minimalist Thickness / Size Slider:** Slim `4px` rounded track (`2px` radius) with accent-filled progress and a crisp `14px` circular thumb (`7px` radius) ringed in `1.5px` active accent.
  * **Overlay-Style Scrollbars:** Ultra-slim `10px` transparent tracks with zero end-cap arrows and translucent rounded pill thumbs (`4px` radius, `32px` minimum length, `22%` opacity at rest lifting to `36–38%` on hover).
* **Iconography & Brand Mark:**
  * **Programmatic `2x` HiDPI Vector Line-Art:** All toolbar and popover icons are drawn on a `24 × 24` virtual grid (rendered at `18px` in the toolbar, `20px` in popovers) with a uniform `1.65px` stroke weight, rounded caps, and rounded joins, dynamically synced to the active theme stroke color. Tool icons (`Text`, `Pen`, `Marker`, `Highlight`) carry a `2.8px`-tall rounded color indicator bar (`1.4px` radius) along their baseline reflecting the tool's live ink color.
  * **Unified Squircle Brand Mark:** Consistent across the `512 × 512` PNG, 7-frame Windows ICO (`16` to `256px`), Retina macOS ICNS (`16` to `1024px`), window titlebar, taskbar/Dock, empty-state card, `.exe`/`.app`, installer/DMG, and `.pdf` file association.

---

## 5. Layout Principles

* **Window & Dialog Proportions:** The main workspace opens at a generous `1200 × 820px` default footprint so a full-width page and the single-row toolbar breathe comfortably without wrapping. The Settings dialog uses a focused `404px` fixed width with `18px` horizontal and `16px` vertical margins and `14px` vertical spacing between grouped cards.
* **Toolbar Horizontal Rhythm:** Anchored by `10px` side margins, `6px` vertical padding, `4px` inter-group spacing, and tight `2–3px` spacing within related button pairs (`Open`/`Save As`, `Undo`/`Redo`, Zoom controls). A flexible stretch spacer separates the primary editing/navigation clusters on the left from the ambient Save Status capsule and Settings gear on the trailing right edge.
* **Virtualized Document Canvas Grid:** Pages are horizontally centered within the viewport with `24px` outer desk margins (`MARGIN_X` / `MARGIN_Y`) and a consistent `20px` vertical page gap (`PAGE_GAP`) that gives each sheet room to breathe during continuous scrolling. Only visible pages plus a `±1` prefetch buffer are rendered into the HiDPI LRU cache (`annots=False` on base bitmaps to prevent vector ghosting), with an `80ms` zoom debounce across `25%–400%` zoom centered on the cursor.
* **Single Source of Truth Geometry:** All annotation coordinates are stored strictly in `72 DPI` PDF logical page points and projected dynamically to Qt viewport pixels at paint/input time—ensuring crisp vector alignment at every zoom level, Windows display scaling factor (`100%–200%+`), and macOS Retina (`2x`) display.
* **Empty-State Optical Balance:** When no document is open, the welcome card is centered horizontally and positioned slightly above geometric vertical center (`45%` of available viewport height, `>= 24px` top clearance) for natural desktop visual gravity.
* **Accessibility & Focus Hygiene:** Every icon-only toolbar button and numeric/zoom input carries an explicit localized `accessibleName()`. Keyboard-navigable controls display clear `1.5px–2px` accent focus rings (`#0066CC` Light / `#409CFF` Dark), while toolbar buttons intentionally keep `NoFocus` so single-key workspace shortcuts (`V`, `T`, `P`, `H`, `E`, `Space`, `Delete`) remain responsive on the canvas at all times.
