"""Application entry point, main window assembly, and bilingual Settings dialog."""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QEvent, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QColor,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QFileOpenEvent,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QShortcut,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from annotations import AnnotationStore, ToolSettings, ToolType
from canvas_view import PdfCanvasView
from commands import DeletePageCommand, MovePageCommand, RotatePageCommand, UndoManager
from i18n import SUPPORTED_LANGUAGES, get_language, set_language, tr
from pdf_engine import PdfDocumentEngine
from persistence import AutoSaveManager, PdfAnnotationSerializer
from theme import (
    ChevronComboBox,
    THEME_DARK,
    THEME_LIGHT,
    apply_window_titlebar_theme,
    build_app_stylesheet,
    configure_app_font,
    get_palette,
    get_theme,
    is_dark_theme,
    set_theme,
)
from thumbnail_sidebar import ThumbnailSidebar
from toolbar import TopToolBar

try:
    from __init__ import __version__ as APP_VERSION
except Exception:
    APP_VERSION = "1.3.3"


def _get_resource_path(rel_path: str) -> Path:
    """Resolve bundled asset path for source runs, Windows EXE, and macOS .app bundles."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / rel_path


def _load_app_icon() -> QIcon:
    icon = QIcon()
    candidates = (
        ("assets/app_icon.png", "assets/app_icon.icns", "assets/app_icon.ico")
        if sys.platform == "darwin"
        else ("assets/app_icon.ico", "assets/app_icon.png")
    )
    for rel in candidates:
        p = _get_resource_path(rel)
        if p.is_file():
            icon.addFile(str(p))
    return icon


class LitePdfApplication(QApplication):
    """QApplication subclass handling macOS Finder Open With / Dock drop QFileOpenEvent."""

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        self._main_window: Optional["MainWindow"] = None
        self.pending_open_path: Optional[str] = None

    def attach_main_window(self, window: "MainWindow") -> None:
        self._main_window = window
        if self.pending_open_path:
            pending = self.pending_open_path
            self.pending_open_path = None
            if not window.engine.is_open and Path(pending).is_file():
                window.open_pdf(pending)

    def event(self, ev: QEvent) -> bool:
        if ev.type() == QEvent.Type.FileOpen and isinstance(ev, QFileOpenEvent):
            file_path = ev.file()
            if file_path and Path(file_path).is_file():
                if self._main_window is not None:
                    self._main_window.open_pdf(file_path)
                    self._main_window.raise_()
                    self._main_window.activateWindow()
                else:
                    self.pending_open_path = file_path
                ev.accept()
                return True
        return super().event(ev)


class ThemePreviewCard(QPushButton):
    """Visual miniature workspace preview card for Light / Dark appearance selection."""

    def __init__(self, theme_code: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._theme_code = theme_code
        self._label_text = ""
        self.setObjectName("ThemeCard")
        self.setCheckable(True)
        self.setFixedHeight(112)
        self.setMinimumWidth(156)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_label(self, text: str) -> None:
        self._label_text = text
        self.setAccessibleName(text)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        pal = get_palette(self._theme_code)
        cur_pal = get_palette()

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        w = float(self.width())
        preview_rect = QRectF(8.0, 8.0, w - 16.0, 68.0)

        p.save()
        clip = QPainterPath()
        clip.addRoundedRect(preview_rect, 4.0, 4.0)
        p.setClipPath(clip)

        # Mini desk surface
        p.fillRect(preview_rect, QColor(pal.canvas_bg))

        # Mini top toolbar strip
        tb_rect = QRectF(preview_rect.x(), preview_rect.y(), preview_rect.width(), 15.0)
        p.fillRect(tb_rect, QColor(pal.toolbar_bg))
        p.setPen(QPen(QColor(pal.page_border), 1.0))
        p.drawLine(tb_rect.bottomLeft(), tb_rect.bottomRight())

        # Mini toolbar controls (left tools + right accent badge)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal.text_secondary))
        p.drawRoundedRect(QRectF(tb_rect.x() + 7, tb_rect.y() + 5, 16, 4.5), 2.0, 2.0)
        p.drawRoundedRect(QRectF(tb_rect.x() + 27, tb_rect.y() + 5, 12, 4.5), 2.0, 2.0)
        p.setBrush(QColor(pal.accent))
        p.drawRoundedRect(QRectF(tb_rect.right() - 19, tb_rect.y() + 5, 12, 4.5), 2.0, 2.0)

        # Mini crisp white PDF sheet inside desk
        sheet_w = preview_rect.width() * 0.56
        sheet_x = preview_rect.x() + (preview_rect.width() - sheet_w) * 0.5
        sheet_rect = QRectF(sheet_x, tb_rect.bottom() + 7.0, sheet_w, 42.0)
        p.setBrush(QColor(*pal.page_shadow_inner))
        p.drawRoundedRect(sheet_rect.translated(0, 1.5), 3.0, 3.0)
        p.setPen(QPen(QColor(pal.page_border), 0.9))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(sheet_rect, 3.0, 3.0)

        # Mini content lines & highlight stroke
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#D1D5DB"))
        p.drawRoundedRect(QRectF(sheet_x + 8, sheet_rect.y() + 8, sheet_w - 18, 3.0), 1.5, 1.5)
        p.setBrush(QColor("#FEF08A"))
        p.drawRoundedRect(QRectF(sheet_x + 8, sheet_rect.y() + 15, sheet_w * 0.62, 4.5), 1.5, 1.5)
        p.setBrush(QColor("#CBD5E1"))
        p.drawRoundedRect(QRectF(sheet_x + 8, sheet_rect.y() + 24, sheet_w - 22, 3.0), 1.5, 1.5)
        p.drawRoundedRect(QRectF(sheet_x + 8, sheet_rect.y() + 31, sheet_w * 0.48, 3.0), 1.5, 1.5)
        p.restore()

        # Preview frame border (nested radius 4px inside 8px card)
        p.setPen(QPen(QColor(pal.page_border), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(preview_rect, 4.0, 4.0)

        # Label underneath
        lbl_font = QFont(self.font())
        lbl_font.setPixelSize(12)
        lbl_font.setWeight(
            QFont.Weight.Medium if self.isChecked() else QFont.Weight.Normal
        )
        p.setFont(lbl_font)
        p.setPen(QColor(cur_pal.accent if self.isChecked() else cur_pal.text_primary))
        p.drawText(
            QRectF(8.0, 80.0, w - 16.0, 24.0),
            Qt.AlignmentFlag.AlignCenter,
            self._label_text,
        )


class SettingsDialog(QDialog):
    """Grouped Settings dialog on a 4px grid with visual Light/Dark theme cards & 11 languages."""

    def __init__(
        self, on_language_changed, on_theme_changed, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._on_language_changed = on_language_changed
        self._on_theme_changed = on_theme_changed
        self.setFixedWidth(416)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # Compact brand identity header
        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(0, 0, 0, 0)
        brand_row.setSpacing(12)
        icon_lbl = QLabel(self)
        icon_path = _get_resource_path("assets/app_icon.png")
        if icon_path.is_file():
            pm = QPixmap(str(icon_path))
            if not pm.isNull():
                dpr = max(1.0, float(self.devicePixelRatioF()))
                scaled = pm.scaled(
                    int(round(32 * dpr)),
                    int(round(32 * dpr)),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                scaled.setDevicePixelRatio(dpr)
                icon_lbl.setPixmap(scaled)
        icon_lbl.setFixedSize(32, 32)
        brand_row.addWidget(icon_lbl)

        brand_title = QLabel("LitePDF", self)
        brand_title.setObjectName("SettingsBrandTitle")
        brand_row.addWidget(brand_title)

        version_pill = QLabel(f"v{APP_VERSION}", self)
        version_pill.setObjectName("VersionPill")
        brand_row.addWidget(version_pill)
        brand_row.addStretch(1)
        root.addLayout(brand_row)

        # Appearance section
        appearance_box = QFrame(self)
        appearance_box.setObjectName("SettingsSection")
        app_layout = QVBoxLayout(appearance_box)
        app_layout.setContentsMargins(16, 16, 16, 16)
        app_layout.setSpacing(12)

        self.theme_label = QLabel()
        self.theme_label.setObjectName("SettingsSectionTitle")
        app_layout.addWidget(self.theme_label)

        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)
        self.light_card = ThemePreviewCard(THEME_LIGHT, appearance_box)
        self.dark_card = ThemePreviewCard(THEME_DARK, appearance_box)
        self._theme_group = QButtonGroup(self)
        self._theme_group.setExclusive(True)
        self._theme_group.addButton(self.light_card)
        self._theme_group.addButton(self.dark_card)

        self.light_card.clicked.connect(lambda: self._on_theme_selected(THEME_LIGHT))
        self.dark_card.clicked.connect(lambda: self._on_theme_selected(THEME_DARK))
        cards_row.addWidget(self.light_card, 1)
        cards_row.addWidget(self.dark_card, 1)
        app_layout.addLayout(cards_row)
        root.addWidget(appearance_box)

        # Language section
        lang_box = QFrame(self)
        lang_box.setObjectName("SettingsSection")
        lang_layout = QHBoxLayout(lang_box)
        lang_layout.setContentsMargins(16, 16, 16, 16)
        lang_layout.setSpacing(12)

        self.lang_label = QLabel()
        self.lang_label.setObjectName("SettingsSectionTitle")
        self.lang_combo = ChevronComboBox()
        for code, native_name in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(native_name, code)
        cur_lang = get_language()
        lang_idx = self.lang_combo.findData(cur_lang)
        if lang_idx >= 0:
            self.lang_combo.setCurrentIndex(lang_idx)
        self.lang_combo.currentIndexChanged.connect(self._on_lang_combo_changed)
        lang_layout.addWidget(self.lang_label)
        lang_layout.addWidget(self.lang_combo, 1)
        root.addWidget(lang_box)

        # Single prominent action button
        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.close_btn = QPushButton()
        self.close_btn.setObjectName("PrimaryButton")
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

        self._sync_theme_cards(get_theme())
        self.retranslate_ui()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        apply_window_titlebar_theme(self, is_dark_theme())

    def _sync_theme_cards(self, theme_code: str) -> None:
        self.light_card.setChecked(theme_code == THEME_LIGHT)
        self.dark_card.setChecked(theme_code == THEME_DARK)
        self.light_card.update()
        self.dark_card.update()

    def select_theme(self, theme_code: str) -> None:
        self._on_theme_selected(theme_code)

    def retranslate_ui(self) -> None:
        self.setWindowTitle(tr("settings_title"))
        self.theme_label.setText(tr("theme_label"))
        self.light_card.set_label(tr("theme_light"))
        self.dark_card.set_label(tr("theme_dark"))
        self.lang_label.setText(tr("language_label"))
        self.close_btn.setText(tr("close_btn"))

    def _on_lang_combo_changed(self, index: int) -> None:
        lang = self.lang_combo.itemData(index)
        if isinstance(lang, str):
            set_language(lang)
            self.retranslate_ui()
            self._on_language_changed()

    def _on_theme_selected(self, theme_code: str) -> None:
        applied = set_theme(theme_code)
        self._sync_theme_cards(applied)
        self._on_theme_changed()
        apply_window_titlebar_theme(self, is_dark_theme())


class MainWindow(QMainWindow):
    """Minimalist PDF reader & annotator main window with automatic native PDF persistence."""

    def __init__(self, initial_pdf: Optional[str] = None) -> None:
        super().__init__()
        self.setWindowTitle(tr("app_title"))
        app_icon = _load_app_icon()
        if not app_icon.isNull():
            self.setWindowIcon(app_icon)
        self.resize(1200, 820)
        self.setAcceptDrops(True)

        self.engine = PdfDocumentEngine()
        self.store = AnnotationStore()
        self.undo_manager = UndoManager()
        self.tool_settings = ToolSettings()
        self.auto_save = AutoSaveManager(self.engine, self.store, parent=self)

        self.toolbar = TopToolBar(self)
        self.sidebar = ThumbnailSidebar(self.engine, self.store, self)
        self.sidebar.hide()
        self.canvas = PdfCanvasView(
            self.engine, self.store, self.undo_manager, self.tool_settings, self
        )

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setObjectName("MainSplitter")
        self.splitter.setHandleWidth(1)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.canvas)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.splitterMoved.connect(self._on_splitter_moved)

        container = QWidget(self)
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)
        vbox.addWidget(self.toolbar)
        vbox.addWidget(self.splitter, stretch=1)
        self.setCentralWidget(container)

        self._mac_menus = None
        self._connect_signals()
        if sys.platform == "darwin":
            self._setup_macos_menu_bar()
        self._register_shortcuts()
        self._select_tool(ToolType.SELECT)

        if initial_pdf:
            self.open_pdf(initial_pdf)

    def _connect_signals(self) -> None:
        self.toolbar.open_requested.connect(self._open_file_dialog)
        self.toolbar.save_as_requested.connect(self._save_as_dialog)
        self.toolbar.export_flattened_requested.connect(self._export_flattened_dialog)
        self.toolbar.sidebar_toggled.connect(self._on_sidebar_toggled)
        self.toolbar.page_jump_requested.connect(self.canvas.go_to_page)
        self.toolbar.zoom_in_requested.connect(self.canvas.zoom_in)
        self.toolbar.zoom_out_requested.connect(self.canvas.zoom_out)
        self.toolbar.zoom_preset_requested.connect(self.canvas.set_zoom)
        self.toolbar.fit_width_requested.connect(self.canvas.fit_width)
        self.toolbar.fit_page_requested.connect(self.canvas.fit_page)

        self.toolbar.tool_selected.connect(self._on_toolbar_tool_selected)
        self.toolbar.color_selected.connect(self._on_color_selected)
        self.toolbar.width_changed.connect(self._on_width_changed)
        self.toolbar.undo_requested.connect(self._do_undo)
        self.toolbar.redo_requested.connect(self._do_redo)
        self.toolbar.save_retry_requested.connect(self.auto_save.save_now)
        self.toolbar.settings_requested.connect(self._open_settings_dialog)

        self.canvas.zoom_changed.connect(self.toolbar.set_zoom_display)
        self.canvas.current_page_changed.connect(self._on_current_page_changed)
        self.canvas.annotations_modified.connect(self._on_annotations_modified)
        self.canvas.textbox_selection_changed.connect(self._on_textbox_selection_changed)
        self.canvas.open_requested.connect(self._open_file_dialog)

        self.sidebar.page_clicked.connect(self.canvas.go_to_page)
        self.sidebar.page_move_requested.connect(self._on_page_move_requested)
        self.sidebar.page_rotate_requested.connect(self._on_page_rotate_requested)
        self.sidebar.page_delete_requested.connect(self._on_page_delete_requested)

        self.auto_save.status_changed.connect(self.toolbar.set_save_status)
        self.undo_manager.add_listener(self._sync_undo_redo_ui)

    def _setup_macos_menu_bar(self) -> None:
        """Create a native macOS global top menu bar synced with all 11 languages."""
        mb = self.menuBar()
        file_menu = mb.addMenu(tr("menu_file"))
        act_open = QAction(tr("open"), self)
        act_open.setShortcut(QKeySequence("Ctrl+O"))
        act_open.triggered.connect(self._open_file_dialog)
        file_menu.addAction(act_open)

        act_save = QAction(tr("menu_save"), self)
        act_save.setShortcut(QKeySequence("Ctrl+S"))
        act_save.triggered.connect(self._on_ctrl_s)
        file_menu.addAction(act_save)

        act_save_as = QAction(tr("save_as"), self)
        act_save_as.setShortcut(QKeySequence("Ctrl+Shift+S"))
        act_save_as.triggered.connect(self._save_as_dialog)
        file_menu.addAction(act_save_as)

        act_export_flat = QAction(tr("dialog_export_flat_title"), self)
        act_export_flat.setShortcut(QKeySequence("Ctrl+Shift+E"))
        act_export_flat.triggered.connect(self._export_flattened_dialog)
        file_menu.addAction(act_export_flat)

        file_menu.addSeparator()
        act_close = QAction(tr("menu_close_window"), self)
        act_close.setShortcut(QKeySequence("Ctrl+W"))
        act_close.triggered.connect(self.close)
        file_menu.addAction(act_close)

        act_settings = QAction(tr("settings_title"), self)
        act_settings.setShortcut(QKeySequence("Ctrl+,"))
        act_settings.setMenuRole(QAction.MenuRole.PreferencesRole)
        act_settings.triggered.connect(self._open_settings_dialog)
        file_menu.addAction(act_settings)

        edit_menu = mb.addMenu(tr("menu_edit"))
        act_undo = QAction(tr("menu_undo"), self)
        act_undo.setShortcut(QKeySequence("Ctrl+Z"))
        act_undo.triggered.connect(self._do_undo)
        edit_menu.addAction(act_undo)

        act_redo = QAction(tr("menu_redo"), self)
        act_redo.setShortcut(QKeySequence("Ctrl+Shift+Z"))
        act_redo.triggered.connect(self._do_redo)
        edit_menu.addAction(act_redo)

        edit_menu.addSeparator()
        act_copy = QAction(tr("menu_copy"), self)
        act_copy.setShortcut(QKeySequence("Ctrl+C"))
        act_copy.triggered.connect(self._do_copy)
        edit_menu.addAction(act_copy)

        view_menu = mb.addMenu(tr("menu_view"))
        act_sidebar = QAction(tr("menu_toggle_sidebar"), self)
        act_sidebar.setShortcut(QKeySequence("Ctrl+B"))
        act_sidebar.triggered.connect(self._toggle_sidebar_shortcut)
        view_menu.addAction(act_sidebar)

        view_menu.addSeparator()
        act_zoom_in = QAction(tr("menu_zoom_in"), self)
        act_zoom_in.setShortcut(QKeySequence("Ctrl++"))
        act_zoom_in.triggered.connect(self.canvas.zoom_in)
        view_menu.addAction(act_zoom_in)

        act_zoom_out = QAction(tr("menu_zoom_out"), self)
        act_zoom_out.setShortcut(QKeySequence("Ctrl+-"))
        act_zoom_out.triggered.connect(self.canvas.zoom_out)
        view_menu.addAction(act_zoom_out)

        act_actual = QAction(tr("menu_actual_size"), self)
        act_actual.setShortcut(QKeySequence("Ctrl+0"))
        act_actual.triggered.connect(lambda: self.canvas.set_zoom(1.0))
        view_menu.addAction(act_actual)

        view_menu.addSeparator()
        act_fit_w = QAction(tr("fit_width_tip"), self)
        act_fit_w.triggered.connect(self.canvas.fit_width)
        view_menu.addAction(act_fit_w)

        act_fit_p = QAction(tr("fit_page_tip"), self)
        act_fit_p.triggered.connect(self.canvas.fit_page)
        view_menu.addAction(act_fit_p)

        self._mac_menus = {
            "file_menu": file_menu,
            "edit_menu": edit_menu,
            "view_menu": view_menu,
            "open": act_open,
            "save": act_save,
            "save_as": act_save_as,
            "export_flat": act_export_flat,
            "close": act_close,
            "settings": act_settings,
            "undo": act_undo,
            "redo": act_redo,
            "copy": act_copy,
            "sidebar": act_sidebar,
            "zoom_in": act_zoom_in,
            "zoom_out": act_zoom_out,
            "actual_size": act_actual,
            "fit_width": act_fit_w,
            "fit_page": act_fit_p,
        }

    def _retranslate_macos_menus(self) -> None:
        if not self._mac_menus:
            return
        m = self._mac_menus
        m["file_menu"].setTitle(tr("menu_file"))
        m["edit_menu"].setTitle(tr("menu_edit"))
        m["view_menu"].setTitle(tr("menu_view"))
        m["open"].setText(tr("open"))
        m["save"].setText(tr("menu_save"))
        m["save_as"].setText(tr("save_as"))
        m["export_flat"].setText(tr("dialog_export_flat_title"))
        m["close"].setText(tr("menu_close_window"))
        m["settings"].setText(tr("settings_title"))
        m["undo"].setText(tr("menu_undo"))
        m["redo"].setText(tr("menu_redo"))
        m["copy"].setText(tr("menu_copy"))
        m["sidebar"].setText(tr("menu_toggle_sidebar"))
        m["zoom_in"].setText(tr("menu_zoom_in"))
        m["zoom_out"].setText(tr("menu_zoom_out"))
        m["actual_size"].setText(tr("menu_actual_size"))
        m["fit_width"].setText(tr("fit_width_tip"))
        m["fit_page"].setText(tr("fit_page_tip"))

    def _register_shortcuts(self) -> None:
        if sys.platform != "darwin":
            QShortcut(QKeySequence("Ctrl+O"), self, activated=self._open_file_dialog)
            QShortcut(QKeySequence("Ctrl+S"), self, activated=self._on_ctrl_s)
            QShortcut(QKeySequence("Ctrl+Shift+S"), self, activated=self._save_as_dialog)
            QShortcut(QKeySequence("Ctrl+Shift+E"), self, activated=self._export_flattened_dialog)
            QShortcut(QKeySequence("Ctrl++"), self, activated=self.canvas.zoom_in)
            QShortcut(QKeySequence("Ctrl+-"), self, activated=self.canvas.zoom_out)
            QShortcut(QKeySequence("Ctrl+0"), self, activated=lambda: self.canvas.set_zoom(1.0))
            QShortcut(QKeySequence("Ctrl+Z"), self, activated=self._do_undo)
            QShortcut(QKeySequence("Ctrl+Shift+Z"), self, activated=self._do_redo)
            QShortcut(QKeySequence("Ctrl+C"), self, activated=self._do_copy)
            QShortcut(QKeySequence("Ctrl+B"), self, activated=self._toggle_sidebar_shortcut)
            QShortcut(QKeySequence("Ctrl+,"), self, activated=self._open_settings_dialog)

        QShortcut(QKeySequence("Ctrl+="), self, activated=self.canvas.zoom_in)
        QShortcut(QKeySequence("Ctrl+Y"), self, activated=self._do_redo)

        QShortcut(QKeySequence("V"), self, activated=lambda: self._tool_shortcut(ToolType.SELECT))
        QShortcut(QKeySequence("T"), self, activated=lambda: self._tool_shortcut(ToolType.TEXT))
        QShortcut(QKeySequence("P"), self, activated=lambda: self._tool_shortcut(self.tool_settings.last_pen_tool))
        QShortcut(QKeySequence("H"), self, activated=lambda: self._tool_shortcut(ToolType.HIGHLIGHT))
        QShortcut(QKeySequence("E"), self, activated=lambda: self._tool_shortcut(ToolType.ERASER))
        QShortcut(QKeySequence("Escape"), self, activated=self._on_escape)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        apply_window_titlebar_theme(self, is_dark_theme())

    def _open_settings_dialog(self) -> None:
        dlg = SettingsDialog(
            on_language_changed=self.retranslate_ui,
            on_theme_changed=self.apply_theme,
            parent=self,
        )
        dlg.exec()

    def apply_theme(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_app_stylesheet())
        apply_window_titlebar_theme(self, is_dark_theme())
        self.toolbar.refresh_theme()
        self.sidebar.refresh_theme()
        self.canvas.viewport().update()

    def retranslate_ui(self) -> None:
        if self.engine.file_path is not None:
            self.setWindowTitle(f"{self.engine.file_path.name} — LitePDF")
        else:
            self.setWindowTitle(tr("app_title"))
        self.toolbar.retranslate_ui()
        self.sidebar.retranslate_ui()
        self._retranslate_macos_menus()
        self.canvas.viewport().update()

    def _is_typing_in_input(self) -> bool:
        if self.canvas.is_editing_text:
            return True
        w = QApplication.focusWidget()
        return isinstance(w, (QLineEdit, QTextEdit)) and w.isVisible()

    def _tool_shortcut(self, tool: ToolType) -> None:
        if self._is_typing_in_input():
            return
        self._select_tool(tool)

    def _on_escape(self) -> None:
        if self.canvas.is_editing_text:
            self.canvas.commit_text_editing()
            return
        self._select_tool(ToolType.SELECT)

    def _on_toolbar_tool_selected(self, tool_key: str) -> None:
        if tool_key == "pen":
            self._select_tool(self.tool_settings.last_pen_tool)
        elif tool_key == ToolType.PEN_SOLID.value:
            self.tool_settings.last_pen_tool = ToolType.PEN_SOLID
            self._select_tool(ToolType.PEN_SOLID)
        elif tool_key == ToolType.PEN_MARKER.value:
            self.tool_settings.last_pen_tool = ToolType.PEN_MARKER
            self._select_tool(ToolType.PEN_MARKER)
        else:
            self._select_tool(ToolType(tool_key))

    def _select_tool(self, tool: ToolType) -> None:
        if tool in (ToolType.PEN_SOLID, ToolType.PEN_MARKER):
            self.tool_settings.last_pen_tool = tool
        self.canvas.set_tool(tool)
        style = self.tool_settings.get(tool)
        self.toolbar.set_active_tool(tool, style.color, style.width)

    def _on_textbox_selection_changed(self, annot) -> None:
        if annot is not None:
            self.toolbar.sync_selected_textbox_style(annot.color, annot.font_size)
        else:
            self.toolbar.sync_selected_textbox_style(None, None)

    def _on_color_selected(self, hex_color: str) -> None:
        if self.canvas.apply_style_to_active_textbox(color=hex_color):
            self.tool_settings.set_color(ToolType.TEXT, hex_color)
            return
        tool = self.canvas.active_tool
        self.tool_settings.set_color(tool, hex_color)
        style = self.tool_settings.get(tool)
        self.toolbar.set_active_tool(tool, style.color, style.width)

    def _on_width_changed(self, width: float) -> None:
        if self.canvas.apply_style_to_active_textbox(font_size=width):
            self.tool_settings.set_width(ToolType.TEXT, width)
            return
        tool = self.canvas.active_tool
        self.tool_settings.set_width(tool, width)
        style = self.tool_settings.get(tool)
        self.toolbar.set_active_tool(tool, style.color, style.width)

    def _do_delete_selected(self) -> None:
        if self._is_typing_in_input():
            return
        self.canvas.delete_selected_annotation()

    def _do_copy(self) -> None:
        if self.canvas.is_editing_text:
            self.canvas._inline_editor.copy()
            return
        w = QApplication.focusWidget()
        if isinstance(w, (QLineEdit, QTextEdit)) and w.isVisible():
            w.copy()
            return
        self.canvas.copy_selected_text()

    def _do_undo(self) -> None:
        if self.canvas.is_editing_text:
            self.canvas._inline_editor.undo()
            return
        w = QApplication.focusWidget()
        if isinstance(w, (QLineEdit, QTextEdit)) and w.isVisible():
            w.undo()
            return
        if self.undo_manager.undo():
            self.canvas.annotations_modified.emit()
            self.sidebar.refresh_annotations()
            self.canvas.viewport().update()

    def _do_redo(self) -> None:
        if self.canvas.is_editing_text:
            self.canvas._inline_editor.redo()
            return
        w = QApplication.focusWidget()
        if isinstance(w, (QLineEdit, QTextEdit)) and w.isVisible():
            w.redo()
            return
        if self.undo_manager.redo():
            self.canvas.annotations_modified.emit()
            self.sidebar.refresh_annotations()
            self.canvas.viewport().update()

    # ------------------------------------------------------------------
    # Thumbnail Sidebar Visibility, Persistence & Page Management
    # ------------------------------------------------------------------
    @staticmethod
    def _ui_settings() -> QSettings:
        return QSettings("LitePDF", "LitePDF")

    def _saved_sidebar_width(self) -> int:
        try:
            w = int(self._ui_settings().value("ui/sidebar_width", 212))
        except Exception:
            w = 212
        return max(168, min(560, w))

    def _apply_sidebar_visibility(self, visible: bool) -> None:
        if not self.engine.is_open:
            visible = False
        self.sidebar.setVisible(visible)
        self.toolbar.set_sidebar_checked(visible)
        if visible:
            w = self._saved_sidebar_width()
            total = max(self.width(), w + 400)
            self.splitter.setSizes([w, max(300, total - w)])
            self.sidebar.set_current_page(self.canvas.current_page_index, ensure_visible=True)

    def _on_sidebar_toggled(self, checked: bool) -> None:
        if not self.engine.is_open:
            self.toolbar.set_sidebar_checked(False)
            return
        s = self._ui_settings()
        s.setValue("ui/sidebar_visible", "true" if checked else "false")
        s.sync()
        self._apply_sidebar_visibility(checked)

    def _toggle_sidebar_shortcut(self) -> None:
        if not self.engine.is_open or self._is_typing_in_input():
            return
        self._on_sidebar_toggled(not self.sidebar.isVisible())

    def _on_splitter_moved(self, _pos: int, _index: int) -> None:
        if self.sidebar.isVisible():
            w = max(168, min(560, int(self.sidebar.width())))
            s = self._ui_settings()
            s.setValue("ui/sidebar_width", w)
            s.sync()

    def _on_current_page_changed(self, cur_1based: int, total: int) -> None:
        self.toolbar.set_page_info(cur_1based, total)
        if cur_1based > 0:
            self.sidebar.set_current_page(cur_1based - 1, ensure_visible=True)

    def _on_annotations_modified(self) -> None:
        self.auto_save.mark_dirty()
        self.sidebar.refresh_annotations()

    def _on_page_structure_changed(self, focus_page_idx: int) -> None:
        self.canvas.commit_text_editing()
        self.canvas.clear_text_selection()
        self.canvas.reload_document()
        if 0 <= focus_page_idx < self.engine.page_count:
            self.canvas.go_to_page(focus_page_idx)
        self.sidebar.reload_document()
        if 0 <= focus_page_idx < self.engine.page_count:
            self.sidebar.set_current_page(focus_page_idx, ensure_visible=True)
            self.toolbar.set_page_info(focus_page_idx + 1, self.engine.page_count)
        self.auto_save.mark_dirty()

    def _on_page_move_requested(self, from_idx: int, to_final_idx: int) -> None:
        if not self.engine.is_open or from_idx == to_final_idx:
            return
        self.canvas.commit_text_editing()
        cmd = MovePageCommand(
            self.engine,
            self.store,
            from_idx,
            to_final_idx,
            self._on_page_structure_changed,
        )
        self.undo_manager.push_and_execute(cmd)

    def _on_page_rotate_requested(self, page_idx: int, delta_deg: int) -> None:
        if not self.engine.is_open:
            return
        self.canvas.commit_text_editing()
        cmd = RotatePageCommand(
            self.engine,
            self.store,
            page_idx,
            delta_deg,
            self._on_page_structure_changed,
        )
        self.undo_manager.push_and_execute(cmd)

    def _on_page_delete_requested(self, page_idx: int) -> None:
        if not self.engine.is_open or self.engine.page_count <= 1:
            return
        self.canvas.commit_text_editing()
        ans = QMessageBox.question(
            self,
            tr("page_delete_confirm_title"),
            tr("page_delete_confirm_body", page=page_idx + 1),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        cmd = DeletePageCommand(
            self.engine,
            self.store,
            page_idx,
            self._on_page_structure_changed,
        )
        self.undo_manager.push_and_execute(cmd)

    def _sync_undo_redo_ui(self) -> None:
        self.toolbar.set_undo_redo_state(
            self.undo_manager.can_undo, self.undo_manager.can_redo
        )

    def _flush_pending_changes(self) -> None:
        self.canvas.commit_text_editing()
        self.auto_save.flush_if_dirty()

    def _on_ctrl_s(self) -> None:
        if not self.engine.is_open:
            return
        self.canvas.commit_text_editing()
        if self.auto_save.is_dirty:
            self.auto_save.save_now()
        else:
            self._save_as_dialog()

    def _save_as_dialog(self) -> None:
        if not self.engine.is_open:
            return
        self.canvas.commit_text_editing()
        default_dir = ""
        if self.engine.file_path is not None:
            default_dir = str(self.engine.file_path.with_stem(self.engine.file_path.stem + "_copy"))
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("dialog_save_as_title"),
            default_dir,
            tr("dialog_pdf_filter"),
        )
        if file_path:
            if self.auto_save.save_as(file_path):
                self.setWindowTitle(f"{Path(file_path).name} — LitePDF")
            else:
                QMessageBox.critical(
                    self,
                    tr("err_save_title"),
                    tr("err_save_body", err=self.auto_save.last_error or tr("err_unknown")),
                )

    def _export_flattened_dialog(self) -> None:
        if not self.engine.is_open:
            return
        self.canvas.commit_text_editing()
        default_dir = ""
        if self.engine.file_path is not None:
            default_dir = str(self.engine.file_path.with_stem(self.engine.file_path.stem + "_flattened"))
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            tr("dialog_export_flat_title"),
            default_dir,
            tr("dialog_pdf_filter"),
        )
        if file_path:
            if not self.auto_save.export_flattened(file_path):
                QMessageBox.critical(
                    self,
                    tr("err_export_title"),
                    tr("err_save_body", err=self.auto_save.last_error or tr("err_unknown")),
                )

    def _open_file_dialog(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            tr("dialog_open_title"),
            "",
            tr("dialog_pdf_filter"),
        )
        if file_path:
            self.open_pdf(file_path)

    def open_pdf(self, path: str | Path) -> None:
        self._flush_pending_changes()
        try:
            self.engine.open_file(path)
        except Exception as exc:
            QMessageBox.critical(self, tr("err_open_title"), tr("err_open_body", err=str(exc)))
            return
        self.undo_manager.clear()
        if self.engine.doc is not None:
            PdfAnnotationSerializer.load_from_document(self.engine.doc, self.store)
        self.setWindowTitle(f"{Path(path).name} — LitePDF")
        self.canvas.reload_document()
        self.sidebar.reload_document()
        self.toolbar.set_sidebar_enabled(True)
        saved_vis = self._ui_settings().value("ui/sidebar_visible", None)
        if saved_vis is None:
            show_sidebar = self.engine.page_count > 1
        else:
            show_sidebar = str(saved_vis).lower() in ("1", "true", "yes")
        self._apply_sidebar_visibility(show_sidebar)
        self.auto_save.reset_for_opened_document()

    def keyPressEvent(self, event) -> None:
        if (
            event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
            and not self._is_typing_in_input()
        ):
            if self.canvas.delete_selected_annotation():
                event.accept()
                return
        super().keyPressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and url.toLocalFile().lower().endswith(".pdf"):
                    self.canvas.set_drag_hover(True)
                    event.acceptProposedAction()
                    return
        super().dragEnterEvent(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.canvas.set_drag_hover(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self.canvas.set_drag_hover(False)
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    path = Path(url.toLocalFile())
                    if path.suffix.lower() == ".pdf" and path.is_file():
                        self.open_pdf(path)
                        event.acceptProposedAction()
                        return
        super().dropEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._flush_pending_changes()
        self.engine.close()
        super().closeEvent(event)


def _extract_initial_pdf_arg(argv: list[str]) -> Optional[str]:
    """Return the first valid local file path from argv (ignoring macOS -psn_* flags)."""
    for raw in argv[1:]:
        cleaned = raw.strip('"')
        if not cleaned or cleaned.startswith("-"):
            continue
        if Path(cleaned).is_file():
            return cleaned
    return None


def main() -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LitePDF.Annotator.App.1")
        except Exception:
            pass
    app = LitePdfApplication(sys.argv)
    app.setApplicationName("LitePDF")
    app.setApplicationDisplayName("LitePDF")
    app.setApplicationVersion(APP_VERSION)
    configure_app_font(app)
    app_icon = _load_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)
    app.setStyleSheet(build_app_stylesheet())
    initial_pdf = _extract_initial_pdf_arg(sys.argv)
    window = MainWindow(initial_pdf=initial_pdf)
    app.attach_main_window(window)
    window.show()
    apply_window_titlebar_theme(window, is_dark_theme())

    if os.environ.get("LITEPDF_SMOKE_TEST") == "1":
        def _finish_smoke() -> None:
            orig_dark = is_dark_theme()
            apply_window_titlebar_theme(window, not orig_dark)
            apply_window_titlebar_theme(window, orig_dark)
            print("FROZEN_APP_SMOKE_OK", flush=True)
            window.close()
            app.quit()

        QTimer.singleShot(600, _finish_smoke)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
