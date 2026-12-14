"""Light and Dark theme engine calibrated to Apple HIG contrast and surface hierarchy."""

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


_PALETTES: Dict[str, ThemePalette] = {
    THEME_LIGHT: ThemePalette(
        canvas_bg="#EAEBEF",
        empty_hint="#5C5C66",
        empty_title="#1D1D1F",
        empty_card_bg="#FFFFFF",
        empty_card_border="#DCDFE6",
        accent="#0066CC",
        accent_hover="#0055B3",
        accent_text="#FFFFFF",
        accent_tint="#E8F2FF",
        paper_accent="#0066CC",
        page_border="#D6D9E0",
        page_shadow_ambient=(15, 23, 42, 7),
        page_shadow_outer=(15, 23, 42, 14),
        page_shadow_inner=(15, 23, 42, 24),
        icon_stroke="#1D1D1F",
        swatch_border="#CBD5E1",
        swatch_border_active="#0066CC",
        toolbar_bg="#FBFBFD",
        sidebar_bg="#F5F5F7",
        sidebar_border="#E2E4E9",
        surface_elevated="#FFFFFF",
        chip_bg="#ECEEF2",
        text_primary="#1D1D1F",
        text_secondary="#5C5C66",
    ),
    THEME_DARK: ThemePalette(
        canvas_bg="#141416",
        empty_hint="#A1A1AA",
        empty_title="#F5F5F7",
        empty_card_bg="#1E1E22",
        empty_card_border="#2E2E34",
        accent="#409CFF",
        accent_hover="#5EACFF",
        accent_text="#0B111A",
        accent_tint="#1A2B40",
        paper_accent="#0066CC",
        page_border="#2A2A30",
        page_shadow_ambient=(0, 0, 0, 55),
        page_shadow_outer=(0, 0, 0, 110),
        page_shadow_inner=(0, 0, 0, 165),
        icon_stroke="#F5F5F7",
        swatch_border="#484852",
        swatch_border_active="#5EACFF",
        toolbar_bg="#1E1E22",
        sidebar_bg="#18181C",
        sidebar_border="#2E2E34",
        surface_elevated="#242429",
        chip_bg="#26262C",
        text_primary="#F5F5F7",
        text_secondary="#A1A1AA",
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


class ChevronComboBox(QComboBox):
    """QComboBox with crisp theme-synced vector chevron replacing the native Windows arrow."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        pal = get_palette()
        if not self.isEnabled():
            color = QColor("#63636E" if is_dark_theme() else "#9CA3AF")
        elif self.underMouse() or (self.view() is not None and self.view().isVisible()):
            color = QColor(pal.accent)
        else:
            color = QColor(pal.text_secondary)

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        cx = float(self.width()) - 12.0
        cy = float(self.height()) * 0.5
        p.drawLine(QPointF(cx - 4.0, cy - 2.0), QPointF(cx, cy + 2.2))
        p.drawLine(QPointF(cx, cy + 2.2), QPointF(cx + 4.0, cy - 2.0))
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
    """Return Apple-HIG-calibrated Qt stylesheet for Light (Archival Studio) or Dark (Midnight Desk)."""
    if is_dark_theme(theme):
        return """
QMainWindow {
    background-color: #141416;
    color: #F5F5F7;
}
QDialog {
    background-color: #1E1E22;
    color: #F5F5F7;
}
QDialog QLabel, #StylePopover QLabel {
    color: #F5F5F7;
    font-size: 13px;
}
#SettingsSection {
    background-color: #242429;
    border: 1px solid #32323A;
    border-radius: 12px;
}
#SettingsSectionTitle {
    color: #A1A1AA;
    font-size: 12px;
    font-weight: 600;
}
#SettingsBrandTitle {
    color: #F5F5F7;
    font-size: 15px;
    font-weight: 600;
}
#VersionPill {
    background-color: #26262C;
    color: #A1A1AA;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}
#ThemeCard {
    background-color: #1C1C20;
    border: 1.5px solid #32323A;
    border-radius: 10px;
    padding: 6px;
}
#ThemeCard:hover {
    border-color: #52525E;
}
#ThemeCard:checked {
    border: 2px solid #409CFF;
    background-color: #1A2B40;
}
#ThemeCard:focus {
    outline: none;
    border: 2px solid #5EACFF;
}
#TopToolBar {
    background-color: #1E1E22;
    border-bottom: 1px solid #2E2E34;
}
#ThumbnailSidebar {
    background-color: #18181C;
    border-right: 1px solid #2E2E34;
}
#SidebarHeader {
    background-color: #18181C;
    border-bottom: 1px solid #2A2A30;
}
#SidebarTitle {
    color: #A1A1AA;
    font-size: 12px;
    font-weight: 600;
}
#SidebarCountPill {
    background-color: #26262C;
    color: #A1A1AA;
    border-radius: 8px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
}
QSplitter#MainSplitter::handle {
    background-color: #2E2E34;
    width: 1px;
}
QSplitter#MainSplitter::handle:hover {
    background-color: #409CFF;
}
#TopToolBar QToolButton#SidebarToggle:checked {
    background-color: #1A2B40;
    border: 1px solid #2E4B70;
}
#StylePopover {
    background-color: #242429;
    border: 1px solid #36363E;
    border-radius: 12px;
}
#ToolbarDivider {
    color: #2E2E34;
    background-color: #2E2E34;
    max-width: 1px;
}
#TopToolBar QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 4px 6px;
    color: #F5F5F7;
    font-size: 13px;
}
#TopToolBar QToolButton:hover {
    background-color: rgba(255, 255, 255, 0.08);
}
#TopToolBar QToolButton:pressed {
    background-color: rgba(255, 255, 255, 0.13);
}
#TopToolBar QToolButton:disabled {
    color: #63636E;
    background-color: transparent;
}
#ToolSegmentedControl {
    background-color: #151518;
    border: 1px solid #2A2A30;
    border-radius: 9px;
}
#ToolSegmentedControl QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 3px 8px;
    color: #A1A1AA;
    font-size: 13px;
}
#ToolSegmentedControl QToolButton:hover {
    color: #F5F5F7;
    background-color: rgba(255, 255, 255, 0.05);
}
#ToolSegmentedControl QToolButton:checked {
    background-color: #2E2E36;
    border: 1px solid #3E3E48;
    color: #5AC8FA;
    font-weight: 600;
}
#TopToolBar QToolButton#StyleButton {
    background-color: #242429;
    border: 1px solid #34343C;
    border-radius: 8px;
    padding: 3px 8px;
    color: #F5F5F7;
}
#TopToolBar QToolButton#StyleButton:hover {
    background-color: #2C2C33;
    border-color: #464652;
}
#TopToolBar QToolButton#StyleButton:disabled {
    background-color: transparent;
    border-color: transparent;
    color: #63636E;
}
#PagePill {
    background-color: #151518;
    border: 1px solid #2A2A30;
    border-radius: 8px;
}
#PageInput {
    background-color: transparent;
    border: none;
    padding: 0px 2px;
    color: #F5F5F7;
    font-size: 13px;
}
#PageInput:focus {
    border: none;
    color: #FFFFFF;
}
#StylePopover QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 5px 4px;
    color: #E4E4E7;
    font-size: 12px;
}
#StylePopover QToolButton:hover {
    background-color: rgba(255, 255, 255, 0.07);
}
#StylePopover QToolButton:checked {
    background-color: #1A2B40;
    border: 1px solid #409CFF;
    color: #5AC8FA;
    font-weight: 600;
}
QPushButton {
    background-color: #2A2A32;
    border: 1px solid #3A3A44;
    border-radius: 8px;
    padding: 6px 14px;
    color: #F5F5F7;
    font-size: 13px;
}
QPushButton:hover {
    background-color: #34343E;
    border-color: #4A4A56;
}
QPushButton#PrimaryButton {
    background-color: #409CFF;
    border: 1px solid #409CFF;
    border-radius: 8px;
    padding: 6px 18px;
    color: #0B111A;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover {
    background-color: #5EACFF;
    border-color: #5EACFF;
}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus {
    outline: none;
    border: 1.5px solid #409CFF;
}
QLineEdit {
    background-color: #18181C;
    border: 1px solid #34343C;
    border-radius: 7px;
    padding: 4px 8px;
    color: #F5F5F7;
    font-size: 13px;
}
QComboBox {
    background-color: #18181C;
    border: 1px solid #34343C;
    border-radius: 7px;
    padding: 4px 22px 4px 8px;
    color: #F5F5F7;
    font-size: 13px;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
    background: transparent;
}
QComboBox::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}
QComboBox QAbstractItemView {
    background-color: #242429;
    color: #F5F5F7;
    border: 1px solid #3A3A44;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #409CFF;
    selection-color: #0B111A;
    outline: 0;
}
QMenu {
    background-color: #242429;
    color: #F5F5F7;
    border: 1px solid #3A3A44;
    border-radius: 8px;
    padding: 4px;
}
QMenu::item {
    padding: 6px 16px;
    border-radius: 5px;
}
QMenu::item:selected {
    background-color: #409CFF;
    color: #0B111A;
}
QToolTip {
    background-color: #242429;
    color: #F5F5F7;
    border: 1px solid #3A3A44;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #34343C;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #409CFF;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #F5F5F7;
    border: 1.5px solid #409CFF;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px 1px;
}
QScrollBar::handle:vertical {
    background: rgba(255, 255, 255, 0.22);
    min-height: 32px;
    border-radius: 4px;
    margin: 1px;
}
QScrollBar::handle:vertical:hover {
    background: rgba(255, 255, 255, 0.36);
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    height: 0px;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 1px 2px;
}
QScrollBar::handle:horizontal {
    background: rgba(255, 255, 255, 0.22);
    min-width: 32px;
    border-radius: 4px;
    margin: 1px;
}
QScrollBar::handle:horizontal:hover {
    background: rgba(255, 255, 255, 0.36);
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
    width: 0px;
}
#MutedLabel {
    color: #A1A1AA;
    font-size: 13px;
}
#SaveBadge {
    padding: 4px 10px;
    border-radius: 11px;
    font-size: 12px;
    font-weight: 500;
    color: #D1D5DB;
    background-color: #2E2E36;
    border: none;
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
    background-color: #EAEBEF;
    color: #1D1D1F;
}
QDialog {
    background-color: #F5F5F7;
    color: #1D1D1F;
}
QDialog QLabel, #StylePopover QLabel {
    color: #1D1D1F;
    font-size: 13px;
}
#SettingsSection {
    background-color: #FFFFFF;
    border: 1px solid #E2E4E9;
    border-radius: 12px;
}
#SettingsSectionTitle {
    color: #5C5C66;
    font-size: 12px;
    font-weight: 600;
}
#SettingsBrandTitle {
    color: #1D1D1F;
    font-size: 15px;
    font-weight: 600;
}
#VersionPill {
    background-color: #ECEEF2;
    color: #5C5C66;
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}
#ThemeCard {
    background-color: #F9FAFB;
    border: 1.5px solid #DCDFE6;
    border-radius: 10px;
    padding: 6px;
}
#ThemeCard:hover {
    border-color: #B4BAC6;
}
#ThemeCard:checked {
    border: 2px solid #0066CC;
    background-color: #E8F2FF;
}
#ThemeCard:focus {
    outline: none;
    border: 2px solid #0066CC;
}
#TopToolBar {
    background-color: #FBFBFD;
    border-bottom: 1px solid #E2E4E9;
}
#ThumbnailSidebar {
    background-color: #F5F5F7;
    border-right: 1px solid #E2E4E9;
}
#SidebarHeader {
    background-color: #F5F5F7;
    border-bottom: 1px solid #E2E4E9;
}
#SidebarTitle {
    color: #5C5C66;
    font-size: 12px;
    font-weight: 600;
}
#SidebarCountPill {
    background-color: #ECEEF2;
    color: #5C5C66;
    border-radius: 8px;
    padding: 1px 7px;
    font-size: 11px;
    font-weight: 600;
}
QSplitter#MainSplitter::handle {
    background-color: #E2E4E9;
    width: 1px;
}
QSplitter#MainSplitter::handle:hover {
    background-color: #0066CC;
}
#TopToolBar QToolButton#SidebarToggle:checked {
    background-color: #E8F2FF;
    border: 1px solid #BFD9F8;
}
#StylePopover {
    background-color: #FFFFFF;
    border: 1px solid #DCDFE6;
    border-radius: 12px;
}
#ToolbarDivider {
    color: #E2E4E9;
    background-color: #E2E4E9;
    max-width: 1px;
}
#TopToolBar QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 4px 6px;
    color: #1D1D1F;
    font-size: 13px;
}
#TopToolBar QToolButton:hover {
    background-color: rgba(0, 0, 0, 0.055);
}
#TopToolBar QToolButton:pressed {
    background-color: rgba(0, 0, 0, 0.095);
}
#TopToolBar QToolButton:disabled {
    color: #9CA3AF;
    background-color: transparent;
}
#ToolSegmentedControl {
    background-color: #ECEEF2;
    border: 1px solid #DFE2E8;
    border-radius: 9px;
}
#ToolSegmentedControl QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 3px 8px;
    color: #5C5C66;
    font-size: 13px;
}
#ToolSegmentedControl QToolButton:hover {
    color: #1D1D1F;
    background-color: rgba(0, 0, 0, 0.04);
}
#ToolSegmentedControl QToolButton:checked {
    background-color: #FFFFFF;
    border: 1px solid #D5D9E2;
    color: #0066CC;
    font-weight: 600;
}
#TopToolBar QToolButton#StyleButton {
    background-color: #FFFFFF;
    border: 1px solid #DCDFE6;
    border-radius: 8px;
    padding: 3px 8px;
    color: #1D1D1F;
}
#TopToolBar QToolButton#StyleButton:hover {
    background-color: #F3F4F6;
    border-color: #C7CBD4;
}
#TopToolBar QToolButton#StyleButton:disabled {
    background-color: transparent;
    border-color: transparent;
    color: #9CA3AF;
}
#PagePill {
    background-color: #ECEEF2;
    border: 1px solid #DFE2E8;
    border-radius: 8px;
}
#PageInput {
    background-color: transparent;
    border: none;
    padding: 0px 2px;
    color: #1D1D1F;
    font-size: 13px;
}
#PageInput:focus {
    border: none;
    color: #000000;
}
#StylePopover QToolButton {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 5px 4px;
    color: #1D1D1F;
    font-size: 12px;
}
#StylePopover QToolButton:hover {
    background-color: rgba(0, 0, 0, 0.055);
}
#StylePopover QToolButton:checked {
    background-color: #E8F2FF;
    border: 1px solid #0066CC;
    color: #0066CC;
    font-weight: 600;
}
QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #D5D9E2;
    border-radius: 8px;
    padding: 6px 14px;
    color: #1D1D1F;
    font-size: 13px;
}
QPushButton:hover {
    background-color: #F3F4F6;
    border-color: #BFC5D1;
}
QPushButton#PrimaryButton {
    background-color: #0066CC;
    border: 1px solid #0066CC;
    border-radius: 8px;
    padding: 6px 18px;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover {
    background-color: #0055B3;
    border-color: #0055B3;
}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus {
    outline: none;
    border: 1.5px solid #0066CC;
}
QLineEdit {
    background-color: #FFFFFF;
    border: 1px solid #D5D9E2;
    border-radius: 7px;
    padding: 4px 8px;
    color: #1D1D1F;
    font-size: 13px;
}
QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #D5D9E2;
    border-radius: 7px;
    padding: 4px 22px 4px 8px;
    color: #1D1D1F;
    font-size: 13px;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
    background: transparent;
}
QComboBox::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #1D1D1F;
    border: 1px solid #DCDFE6;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #0066CC;
    selection-color: #FFFFFF;
    outline: 0;
}
QMenu {
    background-color: #FFFFFF;
    color: #1D1D1F;
    border: 1px solid #DCDFE6;
    border-radius: 8px;
    padding: 4px;
}
QMenu::item {
    padding: 6px 16px;
    border-radius: 5px;
}
QMenu::item:selected {
    background-color: #E8F2FF;
    color: #0066CC;
}
QToolTip {
    background-color: #FFFFFF;
    color: #1D1D1F;
    border: 1px solid #DCDFE6;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #DFE2E8;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #0066CC;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 1.5px solid #0066CC;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px 1px;
}
QScrollBar::handle:vertical {
    background: rgba(29, 29, 31, 0.22);
    min-height: 32px;
    border-radius: 4px;
    margin: 1px;
}
QScrollBar::handle:vertical:hover {
    background: rgba(29, 29, 31, 0.38);
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    height: 0px;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 1px 2px;
}
QScrollBar::handle:horizontal {
    background: rgba(29, 29, 31, 0.22);
    min-width: 32px;
    border-radius: 4px;
    margin: 1px;
}
QScrollBar::handle:horizontal:hover {
    background: rgba(29, 29, 31, 0.38);
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: none;
    width: 0px;
}
#MutedLabel {
    color: #5C5C66;
    font-size: 13px;
}
#SaveBadge {
    padding: 4px 10px;
    border-radius: 11px;
    font-size: 12px;
    font-weight: 500;
    color: #4B5563;
    background-color: #ECEEF2;
    border: none;
}
#SaveBadge[state="saved"] {
    color: #065F46;
    background-color: #D1FAE5;
}
#SaveBadge[state="saving"] {
    color: #92400E;
    background-color: #FEF3C7;
}
#SaveBadge[state="error"] {
    color: #991B1B;
    background-color: #FEE2E2;
}
"""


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
