"""Application entry point, main window assembly, and bilingual Settings dialog."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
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
from i18n import LANG_EN, LANG_ZH, get_language, set_language, tr
from pdf_engine import PdfDocumentEngine
from persistence import AutoSaveManager, PdfAnnotationSerializer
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


APP_STYLESHEET = """
QMainWindow {
    background-color: #E5E7EB;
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
QToolButton:disabled {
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


class SettingsDialog(QDialog):
    """Minimalist Settings dialog supporting live English / Chinese UI switching."""

    def __init__(self, on_language_changed, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._on_language_changed = on_language_changed
        self.setFixedWidth(340)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(14)

        row = QHBoxLayout()
        row.setSpacing(12)
        self.lang_label = QLabel()
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English", LANG_EN)
        self.lang_combo.addItem("简体中文", LANG_ZH)
        cur = get_language()
        idx = self.lang_combo.findData(cur)
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.currentIndexChanged.connect(self._on_combo_changed)
        row.addWidget(self.lang_label)
        row.addWidget(self.lang_combo, 1)
        root.addLayout(row)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.close_btn = QPushButton()
        self.close_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.close_btn)
        root.addLayout(btn_row)

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        self.setWindowTitle(tr("settings_title"))
        self.lang_label.setText(tr("language_label"))
        self.close_btn.setText(tr("close_btn"))

    def _on_combo_changed(self, index: int) -> None:
        lang = self.lang_combo.itemData(index)
        if isinstance(lang, str):
            set_language(lang)
            self.retranslate_ui()
            self._on_language_changed()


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

    def _open_settings_dialog(self) -> None:
        dlg = SettingsDialog(on_language_changed=self.retranslate_ui, parent=self)
        dlg.exec()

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
    app.setStyleSheet(APP_STYLESHEET)
    initial_pdf = sys.argv[1].strip('"') if len(sys.argv) > 1 else None
    if initial_pdf and not Path(initial_pdf).is_file():
        initial_pdf = None
    window = MainWindow(initial_pdf=initial_pdf)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
