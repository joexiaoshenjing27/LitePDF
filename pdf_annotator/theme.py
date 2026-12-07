"""Light and Dark theme engine with QSettings persistence and Windows DWM titlebar support."""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from PySide6.QtCore import QSettings

THEME_LIGHT = "light"
THEME_DARK = "dark"
SUPPORTED_THEMES: Tuple[str, ...] = (THEME_LIGHT, THEME_DARK)


@dataclass(frozen=True)
class ThemePalette:
    """Color tokens shared between QSS widgets, canvas painter, and programmatic icons."""

    canvas_bg: str
    empty_hint: str
    page_border: str
    page_shadow_outer: Tuple[int, int, int, int]
    page_shadow_inner: Tuple[int, int, int, int]
    icon_stroke: str
    swatch_border: str
    swatch_border_active: str


_PALETTES: Dict[str, ThemePalette] = {
    THEME_LIGHT: ThemePalette(
        canvas_bg="#E5E7EB",
        empty_hint="#6B7280",
        page_border="#CBD5E1",
        page_shadow_outer=(15, 23, 42, 18),
        page_shadow_inner=(15, 23, 42, 26),
        icon_stroke="#1F2937",
        swatch_border="#CBD5E1",
        swatch_border_active="#2563EB",
    ),
    THEME_DARK: ThemePalette(
        canvas_bg="#111827",
        empty_hint="#9CA3AF",
        page_border="#374151",
        page_shadow_outer=(0, 0, 0, 95),
        page_shadow_inner=(0, 0, 0, 145),
        icon_stroke="#E5E7EB",
        swatch_border="#4B5563",
        swatch_border_active="#60A5FA",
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
    key = theme if theme in _PALETTES else _current_theme
    return key == THEME_DARK


def get_palette(theme: Optional[str] = None) -> ThemePalette:
    key = theme if theme in _PALETTES else _current_theme
    return _PALETTES.get(key, _PALETTES[THEME_LIGHT])


def build_app_stylesheet(theme: Optional[str] = None) -> str:
    """Return complete Qt stylesheet for the selected Light or Dark theme."""
    if is_dark_theme(theme):
        return """
QMainWindow {
    background-color: #111827;
    color: #F3F4F6;
}
QDialog {
    background-color: #1F2937;
    color: #F3F4F6;
}
QDialog QLabel, #StylePopover QLabel {
    color: #E5E7EB;
    font-size: 13px;
}
#TopToolBar {
    background-color: #1F2937;
    border-bottom: 1px solid #374151;
}
#StylePopover {
    background-color: #1F2937;
    border: 1px solid #4B5563;
    border-radius: 8px;
}
#ToolbarDivider {
    color: #374151;
}
QPushButton, QToolButton {
    background-color: #273244;
    border: 1px solid #374151;
    border-radius: 7px;
    padding: 4px 8px;
    color: #F3F4F6;
    font-size: 13px;
}
QPushButton:hover, QToolButton:hover {
    background-color: #334155;
    border-color: #4B5563;
}
QToolButton:checked {
    background-color: #1E3A8A;
    color: #DBEAFE;
    border: 1.5px solid #60A5FA;
}
QToolButton:disabled, QPushButton:disabled {
    color: #6B7280;
    background-color: #1F2937;
    border-color: #374151;
}
QLineEdit, QComboBox {
    background-color: #111827;
    border: 1px solid #374151;
    border-radius: 5px;
    padding: 3px 6px;
    color: #F3F4F6;
    font-size: 13px;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #60A5FA;
}
QComboBox::drop-down {
    border: none;
    width: 18px;
}
QComboBox QAbstractItemView {
    background-color: #1F2937;
    color: #F3F4F6;
    border: 1px solid #4B5563;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: 0;
}
QMenu {
    background-color: #1F2937;
    color: #F3F4F6;
    border: 1px solid #4B5563;
    border-radius: 6px;
    padding: 4px;
}
QMenu::item {
    padding: 5px 16px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
}
QToolTip {
    background-color: #111827;
    color: #F9FAFB;
    border: 1px solid #4B5563;
    border-radius: 4px;
    padding: 4px 7px;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #374151;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #60A5FA;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #93C5FD;
    border: 1px solid #2563EB;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QScrollBar:vertical {
    background: #111827;
    width: 11px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #4B5563;
    min-height: 28px;
    border-radius: 5px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background: #6B7280;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    height: 0px;
}
QScrollBar:horizontal {
    background: #111827;
    height: 11px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background: #4B5563;
    min-width: 28px;
    border-radius: 5px;
    margin: 2px;
}
QScrollBar::handle:horizontal:hover {
    background: #6B7280;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
    width: 0px;
}
#MutedLabel {
    color: #9CA3AF;
    font-size: 13px;
}
#SaveBadge {
    padding: 3px 10px;
    border-radius: 10px;
    font-size: 12px;
    color: #D1D5DB;
    background-color: #374151;
}
#SaveBadge[state="saved"] {
    color: #6EE7B7;
    background-color: #064E3B;
}
#SaveBadge[state="saving"] {
    color: #FCD34D;
    background-color: #78350F;
}
#SaveBadge[state="error"] {
    color: #FCA5A5;
    background-color: #7F1D1D;
}
"""

    return """
QMainWindow {
    background-color: #E5E7EB;
    color: #1F2937;
}
QDialog {
    background-color: #FFFFFF;
    color: #1F2937;
}
QDialog QLabel, #StylePopover QLabel {
    color: #1F2937;
    font-size: 13px;
}
#TopToolBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #D1D5DB;
}
#StylePopover {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
}
#ToolbarDivider {
    color: #E5E7EB;
}
QPushButton, QToolButton {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 7px;
    padding: 4px 8px;
    color: #1F2937;
    font-size: 13px;
}
QPushButton:hover, QToolButton:hover {
    background-color: #F3F4F6;
    border-color: #D1D5DB;
}
QToolButton:checked {
    background-color: #EFF6FF;
    color: #1D4ED8;
    border: 1.5px solid #3B82F6;
}
QToolButton:disabled, QPushButton:disabled {
    color: #9CA3AF;
}
QLineEdit, QComboBox {
    background-color: #F9FAFB;
    border: 1px solid #D1D5DB;
    border-radius: 5px;
    padding: 3px 6px;
    color: #111827;
    font-size: 13px;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #3B82F6;
}
QComboBox::drop-down {
    border: none;
    width: 18px;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #111827;
    border: 1px solid #D1D5DB;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: 0;
}
QMenu {
    background-color: #FFFFFF;
    color: #1F2937;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 4px;
}
QMenu::item {
    padding: 5px 16px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #EFF6FF;
    color: #1D4ED8;
}
QToolTip {
    background-color: #FFFFFF;
    color: #111827;
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 4px 7px;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #E5E7EB;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #3B82F6;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #2563EB;
    border: 1px solid #1D4ED8;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QScrollBar:vertical {
    background: #E5E7EB;
    width: 11px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background: #9CA3AF;
    min-height: 28px;
    border-radius: 5px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background: #6B7280;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    height: 0px;
}
QScrollBar:horizontal {
    background: #E5E7EB;
    height: 11px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background: #9CA3AF;
    min-width: 28px;
    border-radius: 5px;
    margin: 2px;
}
QScrollBar::handle:horizontal:hover {
    background: #6B7280;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
    width: 0px;
}
#MutedLabel {
    color: #6B7280;
    font-size: 13px;
}
#SaveBadge {
    padding: 3px 10px;
    border-radius: 10px;
    font-size: 12px;
    color: #4B5563;
    background-color: #F3F4F6;
}
#SaveBadge[state="saved"] {
    color: #047857;
    background-color: #D1FAE5;
}
#SaveBadge[state="saving"] {
    color: #B45309;
    background-color: #FEF3C7;
}
#SaveBadge[state="error"] {
    color: #B91C1C;
    background-color: #FEE2E2;
}
"""


def apply_window_titlebar_theme(widget, dark: bool) -> None:
    """Ask Windows 10/11 DWM to draw a dark or light native window title bar."""
    if sys.platform != "win32" or widget is None:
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
