"""Light and Dark theme engine calibrated for quiet editorial chrome and crisp archival paper."""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from PySide6.QtCore import QPointF, QSettings, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPen
from PySide6.QtWidgets import QApplication, QComboBox

THEME_LIGHT = "light"
THEME_DARK = "dark"
SUPPORTED_THEMES: Tuple[str, ...] = (THEME_LIGHT, THEME_DARK)


@dataclass(frozen=True)
class ThemePalette:
    """Semantic design tokens shared across QSS widgets, canvas painter, icons, and previews."""

    canvas_bg: str
    empty_hint: str
    empty_title: str
    empty_card_bg: str
    empty_card_border: str
    accent: str
    accent_hover: str
    accent_text: str
    accent_tint: str
    paper_accent: str
    page_border: str
    page_shadow_ambient: Tuple[int, int, int, int]
    page_shadow_outer: Tuple[int, int, int, int]
    page_shadow_inner: Tuple[int, int, int, int]
    icon_stroke: str
    swatch_border: str
    swatch_border_active: str
    toolbar_bg: str
    sidebar_bg: str
    sidebar_border: str
    surface_elevated: str
    chip_bg: str
    text_primary: str
    text_secondary: str
    status_saved: str
    status_saving: str
    status_error: str


_PALETTES: Dict[str, ThemePalette] = {
    THEME_LIGHT: ThemePalette(
        canvas_bg="#ECEBE7",
        empty_hint="#605E5A",
        empty_title="#1C1B1A",
        empty_card_bg="#FAF9F7",
        empty_card_border="#DFDDD7",
        accent="#005EC4",
        accent_hover="#004DA3",
        accent_text="#FFFFFF",
        accent_tint="#EBF3FC",
        paper_accent="#005EC4",
        page_border="#D5D3CC",
        page_shadow_ambient=(20, 18, 15, 6),
        page_shadow_outer=(20, 18, 15, 12),
        page_shadow_inner=(20, 18, 15, 22),
        icon_stroke="#262523",
        swatch_border="#CCC9C0",
        swatch_border_active="#005EC4",
        toolbar_bg="#FAF9F7",
        sidebar_bg="#F4F3F0",
        sidebar_border="#E2E0DA",
        surface_elevated="#FFFFFF",
        chip_bg="#ECEAE4",
        text_primary="#1C1B1A",
        text_secondary="#605E5A",
        status_saved="#15803D",
        status_saving="#B45309",
        status_error="#B91C1C",
    ),
    THEME_DARK: ThemePalette(
        canvas_bg="#131315",
        empty_hint="#9A9AA3",
        empty_title="#F4F4F5",
        empty_card_bg="#1C1C20",
        empty_card_border="#2C2C33",
        accent="#4DA3FF",
        accent_hover="#6BB3FF",
        accent_text="#0B111A",
        accent_tint="#1A293D",
        paper_accent="#005EC4",
        page_border="#28282E",
        page_shadow_ambient=(0, 0, 0, 14),
        page_shadow_outer=(0, 0, 0, 28),
        page_shadow_inner=(0, 0, 0, 48),
        icon_stroke="#E4E4E7",
        swatch_border="#42424C",
        swatch_border_active="#6BB3FF",
        toolbar_bg="#1C1C20",
        sidebar_bg="#18181B",
        sidebar_border="#2A2A30",
        surface_elevated="#222227",
        chip_bg="#25252B",
        text_primary="#F4F4F5",
        text_secondary="#9A9AA3",
        status_saved="#4ADE80",
        status_saving="#FBBF24",
        status_error="#F87171",
    ),
}


def _settings() -> QSettings:
    return QSettings("LitePDF", "LitePDF")


def load_saved_theme() -> str:
    val = str(_settings().value("ui/theme", THEME_LIGHT))
    return val if val in _PALETTES else THEME_LIGHT


_current_theme: str = load_saved_theme()


def get_theme() -> str:
    return _current_theme


def set_theme(theme: str) -> str:
    global _current_theme
    if theme not in _PALETTES:
        theme = THEME_LIGHT
    _current_theme = theme
    s = _settings()
    s.setValue("ui/theme", theme)
    s.sync()
    return _current_theme


def is_dark_theme(theme: Optional[str] = None) -> bool:
    return (theme or _current_theme) == THEME_DARK


def get_palette(theme: Optional[str] = None) -> ThemePalette:
    return _PALETTES.get(theme or _current_theme, _PALETTES[THEME_LIGHT])


class ChevronComboBox(QComboBox):
    """QComboBox with a crisp 1.5px vector chevron synced to the active Light/Dark palette."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        pal = get_palette()
        if not self.isEnabled():
            color = QColor("#63636E" if is_dark_theme() else "#A8A59E")
        elif self.underMouse() or self.view().isVisible():
            color = QColor(pal.accent)
        else:
            color = QColor(pal.text_secondary)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        cx = float(self.width()) - 12.0
        cy = float(self.height()) * 0.5
        p.drawLine(QPointF(cx - 4.0, cy - 2.0), QPointF(cx, cy + 2.0))
        p.drawLine(QPointF(cx, cy + 2.0), QPointF(cx + 4.0, cy - 2.0))
        p.end()


def default_ui_font_family() -> str:
    """Return the native crisp UI font family for the active operating system."""
    if sys.platform == "darwin":
        return ".AppleSystemUIFont"
    if sys.platform == "win32":
        try:
            if "Segoe UI Variable Text" in set(QFontDatabase.families()):
                return "Segoe UI Variable Text"
        except Exception:
            pass
        return "Segoe UI"
    return "Noto Sans"


def default_cjk_font_family() -> str:
    """Return a clean CJK-capable font family for on-canvas FreeText annotations."""
    if sys.platform == "darwin":
        try:
            families = set(QFontDatabase.families())
            for fam in ("PingFang SC", "Hiragino Sans GB", "STHeiti", "Heiti SC"):
                if fam in families:
                    return fam
        except Exception:
            pass
        return "PingFang SC"
    if sys.platform == "win32":
        return "Microsoft YaHei"
    return "Noto Sans CJK SC"


def default_mono_font_family() -> str:
    """Return a clean tabular monospace font family for numeric counters, zoom, and keycaps."""
    candidates = (
        ("SF Mono", "Menlo", "Monaco")
        if sys.platform == "darwin"
        else ("Cascadia Mono", "Consolas", "Courier New")
        if sys.platform == "win32"
        else ("JetBrains Mono", "DejaVu Sans Mono", "Monospace")
    )
    try:
        families = set(QFontDatabase.families())
        for fam in candidates:
            if fam in families:
                return fam
    except Exception:
        pass
    return candidates[-1]


def configure_app_font(app) -> None:
    """Configure platform-native UI typography (Segoe UI Variable on Windows, SF Pro on macOS)."""
    if app is None:
        return
    try:
        if sys.platform == "darwin":
            font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
            font.setPointSizeF(13.0)
            app.setFont(font)
            return
        family = default_ui_font_family()
        font = QFont(family, 9)
        font.setPointSizeF(9.5)
        app.setFont(font)
    except Exception:
        pass


def build_app_stylesheet(theme: Optional[str] = None) -> str:
    """Return calibrated Qt stylesheet on a 4px grid with nested radii (12 / 8 / 6 / 4)."""
    dark = is_dark_theme(theme)
    pal = get_palette(theme)
    mono = default_mono_font_family()

    if dark:
        tokens = dict(
            win_bg="#131315",
            dlg_bg="#18181B",
            section_bg="#1F1F24",
            section_border="#2C2C33",
            card_bg="#18181B",
            card_border="#2C2C33",
            card_hover_border="#45454F",
            card_checked_bg="#1A293D",
            toolbar_bg=pal.toolbar_bg,
            toolbar_border=pal.sidebar_border,
            sidebar_bg=pal.sidebar_bg,
            sidebar_header_border="#26262C",
            popover_bg=pal.surface_elevated,
            popover_border="#34343C",
            hover_wash="rgba(255, 255, 255, 0.07)",
            press_wash="rgba(255, 255, 255, 0.12)",
            disabled_text="#5C5C66",
            seg_bg="#141417",
            seg_border="#28282E",
            seg_active_bg="#292930",
            seg_active_border="#3C3C46",
            ctrl_bg="#232329",
            ctrl_border="#34343C",
            ctrl_hover_bg="#2A2A32",
            ctrl_hover_border="#484852",
            pill_bg="#161619",
            pill_border="#2A2A30",
            menu_bg="#222227",
            menu_border="#34343C",
            menu_sel_bg="#1E3148",
            slider_track="#32323A",
            slider_knob_bg="#F4F4F5",
            scroll_handle="rgba(244, 244, 245, 0.22)",
            scroll_hover="rgba(244, 244, 245, 0.38)",
            sidebar_toggle_bg="#1A293D",
            sidebar_toggle_border="#2C4A6E",
            muted_text="#9A9AA3",
            text_primary=pal.text_primary,
            accent=pal.accent,
            accent_hover=pal.accent_hover,
            accent_text=pal.accent_text,
            status_error=pal.status_error,
            mono=mono,
        )
    else:
        tokens = dict(
            win_bg="#ECEBE7",
            dlg_bg="#F4F3F0",
            section_bg="#FAF9F7",
            section_border="#E2E0DA",
            card_bg="#F4F3F0",
            card_border="#DFDDD7",
            card_hover_border="#C2BFB7",
            card_checked_bg="#EBF3FC",
            toolbar_bg=pal.toolbar_bg,
            toolbar_border=pal.sidebar_border,
            sidebar_bg=pal.sidebar_bg,
            sidebar_header_border="#E6E4DE",
            popover_bg="#FFFFFF",
            popover_border="#DFDDD7",
            hover_wash="rgba(28, 27, 26, 0.05)",
            press_wash="rgba(28, 27, 26, 0.09)",
            disabled_text="#A8A59E",
            seg_bg="#EFECE6",
            seg_border="#E2E0DA",
            seg_active_bg="#FFFFFF",
            seg_active_border="#D5D3CC",
            ctrl_bg="#FFFFFF",
            ctrl_border="#D8D6CF",
            ctrl_hover_bg="#F7F6F3",
            ctrl_hover_border="#BEBBB2",
            pill_bg="#F2F0EB",
            pill_border="#DFDDD7",
            menu_bg="#FFFFFF",
            menu_border="#DFDDD7",
            menu_sel_bg="#EBF3FC",
            slider_track="#DFDDD7",
            slider_knob_bg="#FFFFFF",
            scroll_handle="rgba(28, 27, 26, 0.20)",
            scroll_hover="rgba(28, 27, 26, 0.36)",
            sidebar_toggle_bg="#EBF3FC",
            sidebar_toggle_border="#BBD6F4",
            muted_text="#605E5A",
            text_primary=pal.text_primary,
            accent=pal.accent,
            accent_hover=pal.accent_hover,
            accent_text=pal.accent_text,
            status_error=pal.status_error,
            mono=mono,
        )

    return """
QMainWindow {{
    background-color: {win_bg};
    color: {text_primary};
}}
QDialog {{
    background-color: {dlg_bg};
    color: {text_primary};
}}
QDialog QLabel, #StylePopover QLabel {{
    color: {text_primary};
    font-size: 13px;
    font-weight: 400;
}}
#SettingsSection {{
    background-color: {section_bg};
    border: 1px solid {section_border};
    border-radius: 12px;
}}
#SettingsSectionTitle {{
    color: {muted_text};
    font-size: 12px;
    font-weight: 500;
}}
#SettingsBrandTitle {{
    color: {text_primary};
    font-size: 16px;
    font-weight: 600;
}}
#VersionPill {{
    background-color: transparent;
    color: {muted_text};
    border: none;
    padding: 0px 4px;
    font-family: "{mono}";
    font-size: 12px;
    font-weight: 400;
}}
#ThemeCard {{
    background-color: {card_bg};
    border: 1px solid {card_border};
    border-radius: 8px;
    padding: 8px;
}}
#ThemeCard:hover {{
    border-color: {card_hover_border};
}}
#ThemeCard:checked {{
    border: 2px solid {accent};
    background-color: {card_checked_bg};
}}
#ThemeCard:focus {{
    outline: none;
    border: 2px solid {accent_hover};
}}
#TopToolBar {{
    background-color: {toolbar_bg};
    border-bottom: 1px solid {toolbar_border};
}}
#ThumbnailSidebar {{
    background-color: {sidebar_bg};
    border-right: 1px solid {toolbar_border};
}}
#SidebarHeader {{
    background-color: {sidebar_bg};
    border-bottom: 1px solid {sidebar_header_border};
}}
#SidebarTitle {{
    color: {muted_text};
    font-size: 12px;
    font-weight: 500;
}}
#SidebarCountPill {{
    background-color: transparent;
    color: {muted_text};
    border: none;
    padding: 0px;
    font-family: "{mono}";
    font-size: 12px;
    font-weight: 400;
}}
QSplitter#MainSplitter::handle {{
    background-color: {toolbar_border};
    width: 1px;
}}
QSplitter#MainSplitter::handle:hover {{
    background-color: {accent};
}}
#TopToolBar QToolButton#SidebarToggle:checked {{
    background-color: {sidebar_toggle_bg};
    border: 1px solid {sidebar_toggle_border};
}}
#StylePopover {{
    background-color: {popover_bg};
    border: 1px solid {popover_border};
    border-radius: 12px;
}}
#ToolbarDivider {{
    color: {toolbar_border};
    background-color: {toolbar_border};
    max-width: 1px;
}}
#TopToolBar QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 4px 6px;
    color: {text_primary};
    font-size: 13px;
    font-weight: 400;
}}
#TopToolBar QToolButton:hover {{
    background-color: {hover_wash};
}}
#TopToolBar QToolButton:pressed {{
    background-color: {press_wash};
}}
#TopToolBar QToolButton:disabled {{
    color: {disabled_text};
    background-color: transparent;
}}
#ToolSegmentedControl {{
    background-color: {seg_bg};
    border: 1px solid {seg_border};
    border-radius: 8px;
}}
#ToolSegmentedControl QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 0px 6px;
    color: {muted_text};
    font-size: 13px;
    font-weight: 500;
}}
#ToolSegmentedControl QToolButton:hover {{
    color: {text_primary};
    background-color: {hover_wash};
}}
#ToolSegmentedControl QToolButton:checked {{
    background-color: {seg_active_bg};
    border: 1px solid {seg_active_border};
    color: {text_primary};
    font-weight: 500;
}}
#TopToolBar QToolButton#StyleButton {{
    background-color: {ctrl_bg};
    border: 1px solid {ctrl_border};
    border-radius: 6px;
    padding: 4px 8px;
    color: {text_primary};
    font-weight: 500;
}}
#TopToolBar QToolButton#StyleButton:hover {{
    background-color: {ctrl_hover_bg};
    border-color: {ctrl_hover_border};
}}
#TopToolBar QToolButton#StyleButton:disabled {{
    color: {disabled_text};
    background-color: transparent;
    border-color: {toolbar_border};
}}
#StylePopover QToolButton {{
    background-color: {card_bg};
    border: 1px solid {card_border};
    border-radius: 6px;
    padding: 4px 8px;
    color: {text_primary};
    font-size: 12px;
    font-weight: 500;
}}
#StylePopover QToolButton:hover {{
    background-color: {ctrl_hover_bg};
}}
#StylePopover QToolButton:checked {{
    background-color: {card_checked_bg};
    border: 1px solid {accent};
    color: {accent};
    font-weight: 500;
}}
QPushButton {{
    background-color: {ctrl_bg};
    border: 1px solid {ctrl_border};
    border-radius: 6px;
    padding: 6px 12px;
    color: {text_primary};
    font-size: 13px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {ctrl_hover_bg};
    border-color: {ctrl_hover_border};
}}
QPushButton#PrimaryButton {{
    background-color: {accent};
    border: 1px solid {accent};
    border-radius: 6px;
    color: {accent_text};
    font-weight: 500;
    padding: 6px 16px;
}}
QPushButton#PrimaryButton:hover {{
    background-color: {accent_hover};
    border-color: {accent_hover};
}}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus {{
    outline: none;
    border-color: {accent};
}}
QComboBox {{
    background-color: {ctrl_bg};
    border: 1px solid {ctrl_border};
    border-radius: 6px;
    padding: 4px 24px 4px 8px;
    color: {text_primary};
    font-size: 12px;
    font-weight: 400;
}}
QComboBox#ZoomCombo {{
    font-family: "{mono}";
}}
QComboBox::drop-down {{
    border: none;
    width: 20px;
}}
QComboBox::down-arrow {{
    image: none;
    width: 0px;
    height: 0px;
}}
QComboBox QAbstractItemView {{
    background-color: {menu_bg};
    color: {text_primary};
    border: 1px solid {menu_border};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {accent};
    selection-color: {accent_text};
    outline: 0;
}}
QMenu {{
    background-color: {menu_bg};
    color: {text_primary};
    border: 1px solid {menu_border};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{
    padding: 6px 12px;
    border-radius: 4px;
    font-size: 13px;
}}
QMenu::item:selected {{
    background-color: {menu_sel_bg};
    color: {accent};
}}
QToolTip {{
    background-color: {menu_bg};
    color: {text_primary};
    border: 1px solid {menu_border};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 12px;
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: {slider_track};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {accent};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {slider_knob_bg};
    border: 1.5px solid {accent};
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px 0px;
}}
QScrollBar::handle:vertical {{
    background: {scroll_handle};
    min-height: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: {scroll_hover};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 0px 2px;
}}
QScrollBar::handle:horizontal {{
    background: {scroll_handle};
    min-width: 32px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {scroll_hover};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: none;
    width: 0px;
}}
QLineEdit {{
    background-color: {ctrl_bg};
    border: 1px solid {ctrl_border};
    border-radius: 6px;
    padding: 4px 6px;
    color: {text_primary};
    font-size: 12px;
}}
#PagePill {{
    background-color: {pill_bg};
    border: 1px solid {pill_border};
    border-radius: 6px;
}}
#PageInput {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 2px 2px;
    color: {text_primary};
    font-family: "{mono}";
    font-size: 12px;
    font-weight: 500;
}}
#PageInput:focus {{
    background-color: {ctrl_bg};
    border: 1px solid {accent};
}}
#MutedLabel {{
    color: {muted_text};
    font-size: 12px;
}}
#MonoLabel {{
    color: {muted_text};
    font-family: "{mono}";
    font-size: 12px;
}}
#SaveBadge {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 0px 8px;
    font-size: 12px;
    font-weight: 400;
    color: {muted_text};
}}
#SaveBadge[state="saved"] {{
    color: {muted_text};
    background-color: transparent;
}}
#SaveBadge[state="saving"] {{
    color: {text_primary};
    background-color: transparent;
}}
#SaveBadge[state="error"] {{
    color: {status_error};
    background-color: transparent;
    border: 1px solid {status_error};
}}
""".format(**tokens)


def _apply_macos_window_appearance(widget, dark: bool) -> None:
    """Sync macOS native NSWindow titlebar appearance (Aqua / DarkAqua) via libobjc."""
    try:
        app = QApplication.instance()
        if app is None or app.platformName().lower() != "cocoa":
            return
        if not widget.isWindow() or widget.windowHandle() is None:
            return
        view_ptr = int(widget.winId())
        if view_ptr <= 0x10000:
            return

        # Ensure AppKit classes (NSAppearance) are loaded in the Objective-C runtime
        ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
        libobjc = ctypes.CDLL("/usr/lib/libobjc.dylib")
        libobjc.objc_getClass.restype = ctypes.c_void_p
        libobjc.objc_getClass.argtypes = [ctypes.c_char_p]
        libobjc.sel_registerName.restype = ctypes.c_void_p
        libobjc.sel_registerName.argtypes = [ctypes.c_char_p]

        # MUST use ctypes.cast (not CFUNCTYPE(...)(func_ptr)) so 64-bit pointers are never truncated.
        msg_id = ctypes.cast(
            libobjc.objc_msgSend,
            ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p),
        )
        msg_id_cstr = ctypes.cast(
            libobjc.objc_msgSend,
            ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p),
        )
        msg_id_id = ctypes.cast(
            libobjc.objc_msgSend,
            ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p),
        )
        msg_void_id = ctypes.cast(
            libobjc.objc_msgSend,
            ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p),
        )

        ns_window = msg_id(ctypes.c_void_p(view_ptr), libobjc.sel_registerName(b"window"))
        if not ns_window:
            return

        ns_string_cls = libobjc.objc_getClass(b"NSString")
        ns_appearance_cls = libobjc.objc_getClass(b"NSAppearance")
        if not ns_string_cls or not ns_appearance_cls:
            return

        name_bytes = b"NSAppearanceNameDarkAqua" if dark else b"NSAppearanceNameAqua"
        ns_name = msg_id_cstr(
            ns_string_cls,
            libobjc.sel_registerName(b"stringWithUTF8String:"),
            name_bytes,
        )
        if not ns_name:
            return
        ns_appearance = msg_id_id(
            ns_appearance_cls,
            libobjc.sel_registerName(b"appearanceNamed:"),
            ns_name,
        )
        if ns_appearance:
            msg_void_id(
                ns_window,
                libobjc.sel_registerName(b"setAppearance:"),
                ns_appearance,
            )
    except Exception:
        pass


def apply_window_titlebar_theme(widget, dark: bool) -> None:
    """Sync native window title bar with Light/Dark theme on Windows 10/11 and macOS."""
    if widget is None:
        return
    if sys.platform == "darwin":
        _apply_macos_window_appearance(widget, dark)
        return
    if sys.platform != "win32":
        return
    try:
        hwnd = int(widget.winId())
        if not hwnd:
            return
        dwmapi = ctypes.windll.dwmapi
        value = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (Win11 / Win10 1903+)
            res = dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)
            )
            if res == 0:
                break
    except Exception:
        pass
