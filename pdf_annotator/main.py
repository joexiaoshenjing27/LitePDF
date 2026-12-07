"""Application entry point, main window assembly, and bilingual Settings dialog."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QIcon, QKeySequence, QShortcut, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from annotations import AnnotationStore, ToolSettings, ToolType
from canvas_view import PdfCanvasView
from commands import UndoManager
from i18n import SUPPORTED_LANGUAGES, get_language, set_language, tr
from pdf_engine import PdfDocumentEngine
from persistence import AutoSaveManager, PdfAnnotationSerializer
from theme import (
    THEME_DARK,
    THEME_LIGHT,
    apply_window_titlebar_theme,
    build_app_stylesheet,
    get_theme,
    is_dark_theme,
    set_theme,
)
from toolbar import TopToolBar


def _get_resource_path(rel_path: str) -> Path:
    """Resolve bundled asset path for both source run and PyInstaller frozen exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / rel_path


def _load_app_icon() -> QIcon:
    for rel in ("assets/app_icon.ico", "assets/app_icon.png"):
        p = _get_resource_path(rel)
        if p.is_file():
            icon = QIcon(str(p))
            if not icon.isNull():
                return icon
    return QIcon()


class SettingsDialog(QDialog):
    """Minimalist Settings dialog supporting live multi-language and Light/Dark theme switching."""

    def __init__(
        self, on_language_changed, on_theme_changed, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self._on_language_changed = on_language_changed
        self._on_theme_changed = on_theme_changed
        self.setFixedWidth(380)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(14)

        form = QGridLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)
        form.setColumnStretch(1, 1)

        self.lang_label = QLabel()
        self.lang_combo = QComboBox()
        for code, native_name in SUPPORTED_LANGUAGES:
            self.lang_combo.addItem(native_name, code)
        cur_lang = get_language()
        lang_idx = self.lang_combo.findData(cur_lang)
        if lang_idx >= 0:
            self.lang_combo.setCurrentIndex(lang_idx)
        self.lang_combo.currentIndexChanged.connect(self._on_lang_combo_changed)
        form.addWidget(self.lang_label, 0, 0)
        form.addWidget(self.lang_combo, 0, 1)

        self.theme_label = QLabel()
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("", THEME_LIGHT)
        self.theme_combo.addItem("", THEME_DARK)
        cur_theme = get_theme()
        theme_idx = self.theme_combo.findData(cur_theme)
        if theme_idx >= 0:
            self.theme_combo.setCurrentIndex(theme_idx)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_combo_changed)
        form.addWidget(self.theme_label, 1, 0)
        form.addWidget(self.theme_combo, 1, 1)

        root.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.close_btn = QPushButton()
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

        self.retranslate_ui()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        apply_window_titlebar_theme(self, is_dark_theme())

    def retranslate_ui(self) -> None:
        self.setWindowTitle(tr("settings_title"))
        self.lang_label.setText(tr("language_label"))
        self.theme_label.setText(tr("theme_label"))
        self.theme_combo.blockSignals(True)
        self.theme_combo.setItemText(0, tr("theme_light"))
        self.theme_combo.setItemText(1, tr("theme_dark"))
        self.theme_combo.blockSignals(False)
        self.close_btn.setText(tr("close_btn"))

    def _on_lang_combo_changed(self, index: int) -> None:
        lang = self.lang_combo.itemData(index)
        if isinstance(lang, str):
            set_language(lang)
            self.retranslate_ui()
            self._on_language_changed()

    def _on_theme_combo_changed(self, index: int) -> None:
        theme = self.theme_combo.itemData(index)
        if isinstance(theme, str):
            set_theme(theme)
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

        self.engine = PdfDocumentEngine()
        self.store = AnnotationStore()
        self.undo_manager = UndoManager()
        self.tool_settings = ToolSettings()
        self.auto_save = AutoSaveManager(self.engine, self.store, parent=self)

        self.toolbar = TopToolBar(self)
        self.canvas = PdfCanvasView(
            self.engine, self.store, self.undo_manager, self.tool_settings, self
        )

        container = QWidget(self)
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)
        vbox.addWidget(self.toolbar)
        vbox.addWidget(self.canvas, stretch=1)
        self.setCentralWidget(container)

        self._connect_signals()
        self._register_shortcuts()
        self._select_tool(ToolType.SELECT)

        if initial_pdf:
            self.open_pdf(initial_pdf)

    def _connect_signals(self) -> None:
        self.toolbar.open_requested.connect(self._open_file_dialog)
        self.toolbar.save_as_requested.connect(self._save_as_dialog)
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
        self.canvas.current_page_changed.connect(self.toolbar.set_page_info)
        self.canvas.annotations_modified.connect(self.auto_save.mark_dirty)
        self.canvas.textbox_selection_changed.connect(self._on_textbox_selection_changed)

        self.auto_save.status_changed.connect(self.toolbar.set_save_status)
        self.undo_manager.add_listener(self._sync_undo_redo_ui)

    def _register_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self._open_file_dialog)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self._on_ctrl_s)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self, activated=self._save_as_dialog)
        QShortcut(QKeySequence("Ctrl+="), self, activated=self.canvas.zoom_in)
        QShortcut(QKeySequence("Ctrl++"), self, activated=self.canvas.zoom_in)
        QShortcut(QKeySequence("Ctrl+-"), self, activated=self.canvas.zoom_out)
        QShortcut(QKeySequence("Ctrl+0"), self, activated=lambda: self.canvas.set_zoom(1.0))
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self._do_undo)
        QShortcut(QKeySequence("Ctrl+Y"), self, activated=self._do_redo)
        QShortcut(QKeySequence("Ctrl+C"), self, activated=self._do_copy)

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
        self.canvas.viewport().update()

    def retranslate_ui(self) -> None:
        if self.engine.file_path is not None:
            self.setWindowTitle(f"{self.engine.file_path.name} — LitePDF")
        else:
            self.setWindowTitle(tr("app_title"))
        self.toolbar.retranslate_ui()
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
        if self._is_typing_in_input():
            return
        self.canvas.copy_selected_text()

    def _do_undo(self) -> None:
        if self._is_typing_in_input():
            return
        if self.undo_manager.undo():
            self.canvas.annotations_modified.emit()
            self.canvas.viewport().update()

    def _do_redo(self) -> None:
        if self._is_typing_in_input():
            return
        if self.undo_manager.redo():
            self.canvas.annotations_modified.emit()
            self.canvas.viewport().update()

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

    def closeEvent(self, event: QCloseEvent) -> None:
        self._flush_pending_changes()
        self.engine.close()
        super().closeEvent(event)


def main() -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LitePDF.Annotator.App.1")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app_icon = _load_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)
    app.setStyleSheet(build_app_stylesheet())
    initial_pdf = sys.argv[1].strip('"') if len(sys.argv) > 1 else None
    if initial_pdf and not Path(initial_pdf).is_file():
        initial_pdf = None
    window = MainWindow(initial_pdf=initial_pdf)
    window.show()
    apply_window_titlebar_theme(window, is_dark_theme())
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
