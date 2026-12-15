"""Virtualized continuous-scroll PDF canvas with full interactive annotation suite."""

from __future__ import annotations

import sys
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QNativeGestureEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QTextOption,
    QWheelEvent,
)
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QMenu, QTextEdit

from annotations import (
    AnnotationBase,
    AnnotationStore,
    FreeTextAnnotation,
    HighlightAnnotation,
    InkAnnotation,
    ToolSettings,
    ToolType,
    build_smooth_path,
    compute_char_smart_highlight,
    compute_char_text_selection,
    is_point_over_text,
    hit_test_annotation,
    measure_wrapped_text_height,
    qcolor_with_alpha,
    simplify_points,
)
from commands import (
    AddAnnotationCommand,
    BatchRemoveAnnotationsCommand,
    ModifyAnnotationCommand,
    RemoveAnnotationCommand,
    UndoManager,
)
from i18n import tr
from pdf_engine import PdfDocumentEngine
from theme import default_cjk_font_family, default_mono_font_family, get_palette, is_dark_theme


@dataclass
class PageLayout:
    """Layout geometry of one PDF page in Qt logical document pixels."""

    page_idx: int
    x: float
    y: float
    width: float
    height: float
    width_pt: float
    height_pt: float

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def right(self) -> float:
        return self.x + self.width


class InlineTextEditor(QTextEdit):
    """IME-friendly overlay editor for creating/editing FreeText annotations in place."""

    editing_finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFrameShape(QTextEdit.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setAcceptRichText(False)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, True)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setStyleSheet(
            f"QTextEdit {{ background: rgba(255, 255, 255, 225); "
            f"border: 1.5px solid {get_palette().paper_accent}; border-radius: 3px; padding: 2px; }}"
        )
        self.hide()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.editing_finished.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class PdfCanvasView(QAbstractScrollArea):
    """Continuous vertical scroll PDF viewport with lazy ±1 page rendering & full annotations."""

    zoom_changed = Signal(float)
    current_page_changed = Signal(int, int)  # (1-based page, total pages)
    annotations_modified = Signal()
    textbox_selection_changed = Signal(object)  # FreeTextAnnotation or None
    open_requested = Signal()

    MIN_ZOOM = 0.25
    MAX_ZOOM = 4.0
    PAGE_GAP = 20.0
    MARGIN_Y = 24.0
    MARGIN_X = 24.0
    ZOOM_DEBOUNCE_MS = 80
    HANDLE_RADIUS_PX = 5.5
    MIN_TEXTBOX_WIDTH_PT = 44.0
    DRAG_THRESHOLD_PX = 3.0

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        undo_manager: UndoManager,
        tool_settings: ToolSettings,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._engine = engine
        self._store = store
        self._undo = undo_manager
        self._tool_settings = tool_settings

        self._zoom: float = 1.0
        self._layouts: List[PageLayout] = []
        self._layout_bottoms: List[float] = []
        self._doc_width: float = 0.0
        self._doc_height: float = 0.0
        self._current_page: int = 0

        # Zoom debounce timer
        self._is_zooming: bool = False
        self._zoom_debounce_timer = QTimer(self)
        self._zoom_debounce_timer.setSingleShot(True)
        self._zoom_debounce_timer.setInterval(self.ZOOM_DEBOUNCE_MS)
        self._zoom_debounce_timer.timeout.connect(self._on_zoom_debounce_finished)

        # Panning state (Space + Left drag or Middle drag)
        self._space_pressed: bool = False
        self._is_panning: bool = False
        self._pan_last_pos: QPoint = QPoint()

        # Architectural empty state CTA hitbox, drag-hover feedback & unified app icon
        self._empty_cta_rect: QRectF = QRectF()
        self._empty_cta_hovered: bool = False
        self._drag_hover_active: bool = False
        icon_base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
        icon_file = icon_base / "assets" / "app_icon.png"
        self._app_icon_pixmap: QPixmap = (
            QPixmap(str(icon_file)) if icon_file.is_file() else QPixmap()
        )

        # Active tool & interactive annotation state
        self._active_tool: ToolType = ToolType.SELECT
        self._selected_annot_id: Optional[str] = None

        # Active ink drawing state
        self._drawing_ink: Optional[InkAnnotation] = None

        # Active highlight drag state
        self._highlight_page_idx: Optional[int] = None
        self._highlight_start_pt: Optional[Tuple[float, float]] = None
        self._preview_highlight: Optional[HighlightAnnotation] = None

        # Active eraser state
        self._eraser_hover_id: Optional[str] = None
        self._erasing_active: bool = False
        self._erased_in_stroke: List[AnnotationBase] = []

        # Text box drag / resize state (works in both SELECT and TEXT modes)
        self._text_drag_mode: Optional[str] = None  # "move" | "resize_left" | "resize_right"
        self._text_drag_start_pt: Tuple[float, float] = (0.0, 0.0)
        self._text_drag_start_vp: QPointF = QPointF()
        self._text_drag_moved: bool = False
        self._text_click_should_edit: bool = False
        self._text_drag_before: Optional[FreeTextAnnotation] = None

        # Native PDF text selection state (default SELECT mode)
        self._selecting_text: bool = False
        self._text_sel_page: Optional[int] = None
        self._text_sel_start_pt: Optional[Tuple[float, float]] = None
        self._text_sel_quads: List[Tuple[float, float, float, float]] = []
        self._text_sel_text: str = ""

        # Inline IME text editor
        self._editing_annot: Optional[FreeTextAnnotation] = None
        self._editing_is_new: bool = False
        self._editing_before: Optional[FreeTextAnnotation] = None
        self._inline_editor = InlineTextEditor(self.viewport())
        self._inline_editor.textChanged.connect(self._on_inline_text_changed)
        self._inline_editor.editing_finished.connect(self.commit_text_editing)

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setFrameShape(QAbstractScrollArea.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.verticalScrollBar().setSingleStep(36)
        self.horizontalScrollBar().setSingleStep(36)
        self.verticalScrollBar().valueChanged.connect(self._on_scroll_changed)
        self.horizontalScrollBar().valueChanged.connect(self._on_scroll_changed)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def engine(self) -> PdfDocumentEngine:
        return self._engine

    @property
    def zoom(self) -> float:
        return self._zoom

    @property
    def current_page_index(self) -> int:
        return self._current_page

    @property
    def active_tool(self) -> ToolType:
        return self._active_tool

    @property
    def selected_annotation_id(self) -> Optional[str]:
        return self._selected_annot_id

    @property
    def is_editing_text(self) -> bool:
        return self._editing_annot is not None

    def set_drag_hover(self, active: bool) -> None:
        if self._drag_hover_active != active:
            self._drag_hover_active = active
            self.viewport().update()

    def _emit_textbox_selection(self) -> None:
        if self._editing_annot is not None:
            self.textbox_selection_changed.emit(self._editing_annot)
            return
        if self._selected_annot_id:
            a = self._store.get(self._selected_annot_id)
            if isinstance(a, FreeTextAnnotation):
                self.textbox_selection_changed.emit(a)
                return
        self.textbox_selection_changed.emit(None)

    def apply_style_to_active_textbox(
        self, color: Optional[str] = None, font_size: Optional[float] = None
    ) -> bool:
        """Update color and/or font_size of the currently editing or selected FreeTextAnnotation."""
        if self._editing_annot is not None:
            annot = self._editing_annot
            if color is not None:
                annot.color = color
            if font_size is not None:
                annot.font_size = max(8.0, min(28.0, float(font_size)))
                annot.height = measure_wrapped_text_height(annot.text, annot.width, annot.font_size)
            self._sync_inline_editor_geometry()
            self._emit_textbox_selection()
            self.viewport().update()
            return True

        if self._selected_annot_id:
            annot = self._store.get(self._selected_annot_id)
            if isinstance(annot, FreeTextAnnotation):
                before = annot.clone()
                changed = False
                if color is not None and annot.color != color:
                    annot.color = color
                    changed = True
                if font_size is not None:
                    new_sz = max(8.0, min(28.0, float(font_size)))
                    if abs(annot.font_size - new_sz) > 1e-3:
                        annot.font_size = new_sz
                        annot.height = measure_wrapped_text_height(
                            annot.text, annot.width, annot.font_size
                        )
                        changed = True
                if changed:
                    self._undo.push_and_execute(
                        ModifyAnnotationCommand(self._store, before, annot),
                        already_executed=True,
                    )
                    self.annotations_modified.emit()
                    self._emit_textbox_selection()
                    self.viewport().update()
                return True
        return False

    def set_tool(self, tool: ToolType) -> None:
        if self._editing_annot is not None:
            self.commit_text_editing()
        self._active_tool = tool
        if tool not in (ToolType.SELECT, ToolType.TEXT):
            self._selected_annot_id = None
        if tool != ToolType.SELECT:
            self.clear_text_selection()
        self._eraser_hover_id = None
        self._update_cursor()
        self._emit_textbox_selection()
        self.viewport().update()

    @property
    def selected_pdf_text(self) -> str:
        return self._text_sel_text

    def clear_text_selection(self) -> None:
        self._selecting_text = False
        self._text_sel_page = None
        self._text_sel_start_pt = None
        self._text_sel_quads = []
        self._text_sel_text = ""

    def copy_selected_text(self) -> bool:
        if not self._text_sel_text:
            return False
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(self._text_sel_text)
        return True

    def reload_document(self) -> None:
        self.commit_text_editing()
        self.clear_text_selection()
        self._selected_annot_id = None
        self._eraser_hover_id = None
        self._current_page = 0
        self._rebuild_layouts()
        self.verticalScrollBar().setValue(0)
        self.horizontalScrollBar().setValue(0)
        if self._engine.is_open and self._engine.page_count > 0:
            self.current_page_changed.emit(1, self._engine.page_count)
            self._ensure_visible_pages_rendered()
        else:
            self.current_page_changed.emit(0, 0)
        self.viewport().update()

    def set_zoom(
        self,
        new_zoom: float,
        anchor_viewport_pos: Optional[QPointF] = None,
        debounce: bool = False,
    ) -> None:
        clamped = max(self.MIN_ZOOM, min(self.MAX_ZOOM, float(new_zoom)))
        if abs(clamped - self._zoom) < 1e-4:
            return

        if anchor_viewport_pos is None:
            vp_rect = self.viewport().rect()
            anchor_viewport_pos = QPointF(vp_rect.width() / 2.0, vp_rect.height() / 2.0)

        anchor_pdf = self.viewport_to_pdf(anchor_viewport_pos)
        old_zoom = self._zoom
        old_doc_x = anchor_viewport_pos.x() + self.horizontalScrollBar().value()
        old_doc_y = anchor_viewport_pos.y() + self.verticalScrollBar().value()

        self._zoom = clamped
        self._rebuild_layouts()

        if anchor_pdf is not None and 0 <= anchor_pdf[0] < len(self._layouts):
            page_idx, pt_x, pt_y = anchor_pdf
            layout = self._layouts[page_idx]
            new_doc_x = layout.x + pt_x * self._zoom
            new_doc_y = layout.y + pt_y * self._zoom
        else:
            ratio = self._zoom / old_zoom
            new_doc_x = old_doc_x * ratio
            new_doc_y = old_doc_y * ratio

        self.horizontalScrollBar().setValue(int(round(new_doc_x - anchor_viewport_pos.x())))
        self.verticalScrollBar().setValue(int(round(new_doc_y - anchor_viewport_pos.y())))

        self._sync_inline_editor_geometry()
        self.zoom_changed.emit(self._zoom)
        if debounce:
            self._is_zooming = True
            self._zoom_debounce_timer.start()
        else:
            self._is_zooming = False
            self._zoom_debounce_timer.stop()
            self._ensure_visible_pages_rendered()
        self.viewport().update()

    def zoom_in(self) -> None:
        self.set_zoom(self._zoom * 1.15)

    def zoom_out(self) -> None:
        self.set_zoom(self._zoom / 1.15)

    def fit_width(self) -> None:
        if not self._engine.is_open or self._engine.page_count == 0:
            return
        page_idx = max(0, min(self._current_page, self._engine.page_count - 1))
        w_pt, _ = self._engine.page_sizes[page_idx]
        avail_w = max(120.0, float(self.viewport().width()) - 2.0 * self.MARGIN_X)
        self.set_zoom(avail_w / w_pt)

    def fit_page(self) -> None:
        if not self._engine.is_open or self._engine.page_count == 0:
            return
        page_idx = max(0, min(self._current_page, self._engine.page_count - 1))
        w_pt, h_pt = self._engine.page_sizes[page_idx]
        avail_w = max(120.0, float(self.viewport().width()) - 2.0 * self.MARGIN_X)
        avail_h = max(120.0, float(self.viewport().height()) - 2.0 * self.MARGIN_Y)
        self.set_zoom(min(avail_w / w_pt, avail_h / h_pt))

    def go_to_page(self, page_idx: int) -> None:
        if not self._layouts:
            return
        clamped = max(0, min(page_idx, len(self._layouts) - 1))
        layout = self._layouts[clamped]
        target_y = max(0, int(round(layout.y - self.MARGIN_Y / 2.0)))
        self.verticalScrollBar().setValue(target_y)
        self._update_current_page()
        self._ensure_visible_pages_rendered()
        self.viewport().update()

    def delete_selected_annotation(self) -> bool:
        if not self._selected_annot_id:
            return False
        annot = self._store.get(self._selected_annot_id)
        if annot is None:
            self._selected_annot_id = None
            return False
        self._undo.push_and_execute(RemoveAnnotationCommand(self._store, annot))
        self._selected_annot_id = None
        self.annotations_modified.emit()
        self._emit_textbox_selection()
        self.viewport().update()
        return True

    # ------------------------------------------------------------------
    # Coordinate Transforms (72 DPI PDF Logical <-> Qt Viewport Logical)
    # ------------------------------------------------------------------
    def pdf_to_viewport(self, page_idx: int, pt_x: float, pt_y: float) -> QPointF:
        layout = self._layouts[page_idx]
        sx = float(self.horizontalScrollBar().value())
        sy = float(self.verticalScrollBar().value())
        return QPointF(
            layout.x + pt_x * self._zoom - sx,
            layout.y + pt_y * self._zoom - sy,
        )

    def pdf_rect_to_viewport(
        self, page_idx: int, x0: float, y0: float, x1: float, y1: float
    ) -> QRectF:
        p0 = self.pdf_to_viewport(page_idx, x0, y0)
        p1 = self.pdf_to_viewport(page_idx, x1, y1)
        return QRectF(p0, p1).normalized()

    def viewport_to_pdf(
        self, view_pos: QPointF, clamp_to_page: bool = False
    ) -> Optional[Tuple[int, float, float]]:
        if not self._layouts:
            return None
        doc_x = view_pos.x() + float(self.horizontalScrollBar().value())
        doc_y = view_pos.y() + float(self.verticalScrollBar().value())

        idx = bisect_right(self._layout_bottoms, doc_y)
        if idx >= len(self._layouts):
            if not clamp_to_page:
                return None
            idx = len(self._layouts) - 1

        layout = self._layouts[idx]
        if not clamp_to_page:
            if not (layout.y <= doc_y <= layout.bottom and layout.x <= doc_x <= layout.right):
                return None

        pt_x = (doc_x - layout.x) / self._zoom
        pt_y = (doc_y - layout.y) / self._zoom
        if clamp_to_page:
            pt_x = max(0.0, min(layout.width_pt, pt_x))
            pt_y = max(0.0, min(layout.height_pt, pt_y))
        return (idx, pt_x, pt_y)

    # ------------------------------------------------------------------
    # Virtualized Layout & Visibility Window
    # ------------------------------------------------------------------
    def _rebuild_layouts(self) -> None:
        self._layouts.clear()
        self._layout_bottoms.clear()
        if not self._engine.is_open or self._engine.page_count == 0:
            self._doc_width = 0.0
            self._doc_height = 0.0
            self._update_scrollbars()
            return

        vp_w = float(self.viewport().width())
        max_page_w = max(w_pt * self._zoom for w_pt, _ in self._engine.page_sizes)
        content_w = max(vp_w, max_page_w + 2.0 * self.MARGIN_X)

        y = self.MARGIN_Y
        for idx, (w_pt, h_pt) in enumerate(self._engine.page_sizes):
            w_px = w_pt * self._zoom
            h_px = h_pt * self._zoom
            x_px = (content_w - w_px) / 2.0
            layout = PageLayout(idx, x_px, y, w_px, h_px, w_pt, h_pt)
            self._layouts.append(layout)
            self._layout_bottoms.append(layout.bottom)
            y += h_px + self.PAGE_GAP

        self._doc_width = content_w
        self._doc_height = y - self.PAGE_GAP + self.MARGIN_Y
        self._update_scrollbars()

    def _update_scrollbars(self) -> None:
        vp_w = self.viewport().width()
        vp_h = self.viewport().height()
        h_max = max(0, int(round(self._doc_width - vp_w)))
        v_max = max(0, int(round(self._doc_height - vp_h)))
        self.horizontalScrollBar().setPageStep(vp_w)
        self.horizontalScrollBar().setRange(0, h_max)
        self.verticalScrollBar().setPageStep(vp_h)
        self.verticalScrollBar().setRange(0, v_max)

    def visible_page_range(self) -> Tuple[int, int]:
        if not self._layouts:
            return (-1, -1)
        scroll_y = float(self.verticalScrollBar().value())
        view_bottom = scroll_y + float(self.viewport().height())
        first = bisect_right(self._layout_bottoms, scroll_y)
        if first >= len(self._layouts):
            first = len(self._layouts) - 1
        last = first
        while last + 1 < len(self._layouts) and self._layouts[last + 1].y <= view_bottom:
            last += 1
        return (first, last)

    def prefetch_page_range(self) -> Tuple[int, int]:
        first, last = self.visible_page_range()
        if first < 0:
            return (-1, -1)
        return (max(0, first - 1), min(len(self._layouts) - 1, last + 1))

    def _ensure_visible_pages_rendered(self) -> None:
        if not self._engine.is_open:
            return
        start_idx, end_idx = self.prefetch_page_range()
        if start_idx < 0:
            return
        dpr = max(1.0, float(self.devicePixelRatioF()))
        for idx in range(start_idx, end_idx + 1):
            self._engine.render_page(idx, self._zoom, dpr)

    def _on_zoom_debounce_finished(self) -> None:
        self._is_zooming = False
        self._ensure_visible_pages_rendered()
        self.viewport().update()

    def _on_scroll_changed(self, _value: int) -> None:
        self._update_current_page()
        self._sync_inline_editor_geometry()
        if not self._is_zooming:
            self._ensure_visible_pages_rendered()
        self.viewport().update()

    def _update_current_page(self) -> None:
        if not self._layouts:
            return
        center_y = float(self.verticalScrollBar().value()) + float(self.viewport().height()) * 0.4
        idx = bisect_right(self._layout_bottoms, center_y)
        idx = max(0, min(idx, len(self._layouts) - 1))
        if idx != self._current_page:
            self._current_page = idx
            self.current_page_changed.emit(idx + 1, len(self._layouts))

    def _update_cursor(self) -> None:
        if self._is_panning:
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
        elif self._space_pressed:
            self.viewport().setCursor(Qt.CursorShape.OpenHandCursor)
        elif self._active_tool == ToolType.TEXT:
            self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        elif self._active_tool in (ToolType.PEN_SOLID, ToolType.PEN_MARKER, ToolType.HIGHLIGHT, ToolType.ERASER):
            self.viewport().setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.viewport().unsetCursor()

    # ------------------------------------------------------------------
    # Inline IME Text Box Editing & Handles
    # ------------------------------------------------------------------
    def _begin_text_editing(self, annot: FreeTextAnnotation, is_new: bool) -> None:
        self.commit_text_editing()
        self._editing_annot = annot
        self._editing_is_new = is_new
        self._editing_before = None if is_new else annot.clone()
        self._selected_annot_id = annot.id

        self._inline_editor.blockSignals(True)
        self._inline_editor.setPlainText(annot.text)
        self._inline_editor.blockSignals(False)
        self._sync_inline_editor_geometry()
        self._inline_editor.show()
        self._inline_editor.setFocus()
        cursor = self._inline_editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self._inline_editor.setTextCursor(cursor)
        self._emit_textbox_selection()
        self.viewport().update()

    def _sync_inline_editor_geometry(self) -> None:
        annot = self._editing_annot
        if annot is None or not (0 <= annot.page_idx < len(self._layouts)):
            return
        rect_vp = self.pdf_rect_to_viewport(
            annot.page_idx, annot.x, annot.y, annot.x + annot.width, annot.y + annot.height
        )
        font = QFont(default_cjk_font_family())
        font.setPixelSize(max(9, int(round(annot.font_size * self._zoom))))
        self._inline_editor.setFont(font)
        self._inline_editor.setStyleSheet(
            f"QTextEdit {{ background: rgba(255, 255, 255, 235); color: {annot.color}; "
            f"border: 1.5px solid {get_palette().paper_accent}; border-radius: 3px; padding: 2px; }}"
        )
        self._inline_editor.setGeometry(
            int(round(rect_vp.x())),
            int(round(rect_vp.y())),
            max(48, int(round(rect_vp.width()))),
            max(28, int(round(rect_vp.height())) + 6),
        )

    def _on_inline_text_changed(self) -> None:
        annot = self._editing_annot
        if annot is None:
            return
        annot.text = self._inline_editor.toPlainText()
        annot.height = measure_wrapped_text_height(
            annot.text, annot.width, annot.font_size
        )
        self._sync_inline_editor_geometry()

    def commit_text_editing(self) -> None:
        annot = self._editing_annot
        if annot is None:
            return
        text = self._inline_editor.toPlainText()
        annot.text = text
        annot.height = measure_wrapped_text_height(text, annot.width, annot.font_size)

        is_new = self._editing_is_new
        before = self._editing_before

        self._editing_annot = None
        self._editing_is_new = False
        self._editing_before = None
        self._inline_editor.hide()
        self.setFocus()

        if not text.strip():
            if not is_new and before is not None:
                self._undo.push_and_execute(RemoveAnnotationCommand(self._store, before))
                self.annotations_modified.emit()
            self._selected_annot_id = None
        else:
            if is_new:
                self._undo.push_and_execute(AddAnnotationCommand(self._store, annot))
                self._selected_annot_id = annot.id
                self.annotations_modified.emit()
            elif before is not None and (
                before.text != annot.text
                or before.color != annot.color
                or abs(before.font_size - annot.font_size) > 0.1
                or abs(before.height - annot.height) > 0.5
                or abs(before.width - annot.width) > 0.5
            ):
                self._undo.push_and_execute(ModifyAnnotationCommand(self._store, before, annot))
                self._selected_annot_id = annot.id
                self.annotations_modified.emit()

        self._emit_textbox_selection()
        self.viewport().update()

    def _get_textbox_handle_rects(self, annot: FreeTextAnnotation) -> Tuple[QRectF, QRectF]:
        rect = self.pdf_rect_to_viewport(
            annot.page_idx, annot.x, annot.y, annot.x + annot.width, annot.y + annot.height
        )
        r = self.HANDLE_RADIUS_PX
        cy = rect.center().y()
        left_h = QRectF(rect.left() - r, cy - r, r * 2.0, r * 2.0)
        right_h = QRectF(rect.right() - r, cy - r, r * 2.0, r * 2.0)
        return (left_h, right_h)

    def _hit_textbox_handle(self, vp_pos: QPointF) -> Optional[Tuple[FreeTextAnnotation, str]]:
        if not self._selected_annot_id:
            return None
        annot = self._store.get(self._selected_annot_id)
        if not isinstance(annot, FreeTextAnnotation):
            return None
        left_h, right_h = self._get_textbox_handle_rects(annot)
        if left_h.adjusted(-5, -5, 5, 5).contains(vp_pos):
            return (annot, "resize_left")
        if right_h.adjusted(-5, -5, 5, 5).contains(vp_pos):
            return (annot, "resize_right")
        return None

    def _find_topmost_textbox(self, page_idx: int, pt_x: float, pt_y: float) -> Optional[FreeTextAnnotation]:
        for annot in reversed(self._store.get_page_annotations(page_idx)):
            if isinstance(annot, FreeTextAnnotation) and hit_test_annotation(annot, pt_x, pt_y, tolerance_pt=5.0):
                return annot
        return None

    def _find_topmost_annotation(self, page_idx: int, pt_x: float, pt_y: float) -> Optional[AnnotationBase]:
        tol = max(4.0, 7.0 / self._zoom)
        for annot in reversed(self._store.get_page_annotations(page_idx)):
            if hit_test_annotation(annot, pt_x, pt_y, tolerance_pt=tol):
                return annot
        return None

    # ------------------------------------------------------------------
    # Paint Pipeline (Base Page + Vector Annotations + Active Previews)
    # ------------------------------------------------------------------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rebuild_layouts()
        self._sync_inline_editor_geometry()
        if not self._is_zooming:
            self._ensure_visible_pages_rendered()
        self.viewport().update()

    def paintEvent(self, event: QPaintEvent) -> None:
        pal = get_palette()
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        painter.fillRect(self.viewport().rect(), QColor(pal.canvas_bg))

        if not self._engine.is_open or not self._layouts:
            self._paint_empty_state(painter)
            return

        self._empty_cta_rect = QRectF()
        first, last = self.visible_page_range()
        if first < 0:
            return

        sx = float(self.horizontalScrollBar().value())
        sy = float(self.verticalScrollBar().value())
        dpr = max(1.0, float(self.devicePixelRatioF()))

        for idx in range(first, last + 1):
            layout = self._layouts[idx]
            page_rect = QRectF(layout.x - sx, layout.y - sy, layout.width, layout.height)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*pal.page_shadow_ambient))
            painter.drawRoundedRect(page_rect.translated(0, 6).adjusted(-4, -2, 4, 5), 5.0, 5.0)
            painter.setBrush(QColor(*pal.page_shadow_outer))
            painter.drawRoundedRect(page_rect.translated(0, 3).adjusted(-2, -1, 2, 3), 3.5, 3.5)
            painter.setBrush(QColor(*pal.page_shadow_inner))
            painter.drawRoundedRect(page_rect.translated(0, 1).adjusted(-0.5, 0, 0.5, 1.5), 2.0, 2.0)
            painter.fillRect(page_rect, QColor("#FFFFFF"))

            img = self._engine.get_cached_image(idx, self._zoom, dpr)
            if img is None and not self._is_zooming:
                img = self._engine.render_page(idx, self._zoom, dpr)
            if img is None:
                img = self._engine.get_preview_image(idx)
            if img is not None:
                painter.drawImage(page_rect, img)

            painter.save()
            painter.setClipRect(page_rect)
            self._paint_page_annotations(painter, idx)
            painter.restore()

            painter.setPen(QPen(QColor(pal.page_border), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(page_rect)

        if self._drag_hover_active:
            self._paint_drag_overlay(painter)

    def _paint_drag_overlay(self, painter: QPainter) -> None:
        pal = get_palette()
        vp = QRectF(self.viewport().rect())
        scrim = QColor(20, 20, 22, 185) if is_dark_theme() else QColor(234, 235, 239, 175)
        painter.fillRect(vp, scrim)

        frame_rect = vp.adjusted(20.0, 20.0, -20.0, -20.0)
        painter.setPen(QPen(QColor(pal.accent), 2.0, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(frame_rect, 16.0, 16.0)

        banner_w = min(340.0, max(220.0, vp.width() - 80.0))
        banner_h = 64.0
        banner_rect = QRectF(
            (vp.width() - banner_w) * 0.5,
            (vp.height() - banner_h) * 0.5,
            banner_w,
            banner_h,
        )
        if not is_dark_theme():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*pal.page_shadow_outer))
            painter.drawRoundedRect(banner_rect.translated(0, 4).adjusted(-2, -1, 2, 2), 14.0, 14.0)
        painter.setPen(QPen(QColor(pal.accent), 1.5))
        painter.setBrush(QColor(pal.empty_card_bg))
        painter.drawRoundedRect(banner_rect, 12.0, 12.0)

        font = QFont(self.font())
        font.setPixelSize(14)
        font.setWeight(QFont.Weight.Medium)
        painter.setFont(font)
        painter.setPen(QColor(pal.text_primary))
        painter.drawText(
            banner_rect.adjusted(16.0, 0.0, -16.0, 0.0),
            Qt.AlignmentFlag.AlignCenter,
            tr("drop_pdf_hint"),
        )

    def _paint_empty_state(self, painter: QPainter) -> None:
        pal = get_palette()
        dark = is_dark_theme()
        vp = self.viewport().rect()
        card_w = min(420.0, max(288.0, float(vp.width()) - 48.0))
        card_h = 280.0
        cx = (vp.width() - card_w) * 0.5
        cy = max(24.0, (vp.height() - card_h) * 0.44)
        card_rect = QRectF(cx, cy, card_w, card_h)

        # Light theme gets a quiet neutral grounding shadow; dark theme relies on surface step + hairline
        if not dark:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*pal.page_shadow_ambient))
            painter.drawRoundedRect(card_rect.translated(0, 8).adjusted(-2, 0, 2, 4), 14.0, 14.0)
            painter.setBrush(QColor(*pal.page_shadow_outer))
            painter.drawRoundedRect(card_rect.translated(0, 3).adjusted(0, 0, 0, 1), 12.0, 12.0)

        if self._drag_hover_active:
            painter.setPen(QPen(QColor(pal.accent), 1.5, Qt.PenStyle.DashLine))
            painter.setBrush(QColor(pal.accent_tint))
        else:
            painter.setPen(QPen(QColor(pal.empty_card_border), 1.0))
            painter.setBrush(QColor(pal.empty_card_bg))
        painter.drawRoundedRect(card_rect, 12.0, 12.0)

        # Signature focal vignette: miniature archival PDF sheet on a recessed desk tray
        tray_w, tray_h = 152.0, 84.0
        tx = cx + (card_w - tray_w) * 0.5
        ty = cy + 24.0
        tray_rect = QRectF(tx, ty, tray_w, tray_h)
        painter.setPen(QPen(QColor(pal.empty_card_border), 1.0))
        painter.setBrush(QColor(pal.canvas_bg))
        painter.drawRoundedRect(tray_rect, 8.0, 8.0)

        # Back sheet (subtle archival stack depth)
        painter.save()
        painter.translate(tx + tray_w * 0.5 - 12.0, ty + tray_h * 0.5 + 3.0)
        painter.rotate(-4.0)
        back_sheet = QRectF(-28.0, -32.0, 56.0, 64.0)
        painter.setPen(QPen(QColor("#D5D3CC" if not dark else "#3A3A44"), 1.0))
        painter.setBrush(QColor("#F7F6F3" if not dark else "#ECEBE7"))
        painter.drawRoundedRect(back_sheet, 3.0, 3.0)
        painter.restore()

        # Front crisp white archival PDF sheet with real highlight & cobalt ink mark
        sw, sh = 64.0, 72.0
        sx = tx + (tray_w - sw) * 0.5 + 6.0
        sy = ty + (tray_h - sh) * 0.5
        sheet_rect = QRectF(sx, sy, sw, sh)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 26 if dark else 16))
        painter.drawRoundedRect(sheet_rect.translated(0, 2), 4.0, 4.0)
        painter.setPen(QPen(QColor("#D5D3CC" if not dark else "#454550"), 1.0))
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawRoundedRect(sheet_rect, 3.0, 3.0)

        # Tiny crimson archival ribbon bookmark echoing the LitePDF mark
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#DC2626"))
        painter.drawRoundedRect(QRectF(sx + 8.0, sy + 1.0, 6.0, 12.0), 1.0, 1.0)

        # Translucent golden highlighter wash across line 2
        painter.setBrush(QColor(250, 204, 21, 130))
        painter.drawRoundedRect(QRectF(sx + 8.0, sy + 27.0, 42.0, 7.0), 1.5, 1.5)

        # Crisp editorial text lines
        painter.setPen(QPen(QColor("#8E8B84"), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(sx + 18.0, sy + 11.0), QPointF(sx + sw - 10.0, sy + 11.0))
        painter.setPen(QPen(QColor("#C8C5BD"), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(sx + 10.0, sy + 21.0), QPointF(sx + sw - 10.0, sy + 21.0))
        painter.drawLine(QPointF(sx + 10.0, sy + 30.5), QPointF(sx + sw - 14.0, sy + 30.5))
        painter.drawLine(QPointF(sx + 10.0, sy + 40.0), QPointF(sx + sw - 18.0, sy + 40.0))
        painter.drawLine(QPointF(sx + 10.0, sy + 49.0), QPointF(sx + sw - 26.0, sy + 49.0))

        # Delicate drafting cobalt ink stroke at bottom-right of sheet
        ink_path = QPainterPath()
        ink_path.moveTo(sx + 34.0, sy + 57.0)
        ink_path.quadTo(sx + 44.0, sy + 52.0, sx + 54.0, sy + 58.0)
        painter.setPen(QPen(QColor(pal.paper_accent), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(ink_path)

        # Title (4px rhythm below vignette)
        content_top = ty + tray_h + 16.0
        title_font = QFont(self.font())
        title_font.setPixelSize(16)
        title_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.setPen(QColor(pal.empty_title))
        painter.drawText(
            QRectF(cx + 24.0, content_top, card_w - 48.0, 22.0),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            "LitePDF",
        )

        # Hint copy (switches to drag-drop prompt while dragging a local .pdf)
        hint_font = QFont(self.font())
        hint_font.setPixelSize(13)
        if self._drag_hover_active:
            hint_font.setWeight(QFont.Weight.Medium)
            painter.setPen(QColor(pal.accent))
            hint_text = tr("drop_pdf_hint")
        else:
            hint_font.setWeight(QFont.Weight.Normal)
            painter.setPen(QColor(pal.empty_hint))
            hint_text = tr("empty_hint")
        painter.setFont(hint_font)
        painter.drawText(
            QRectF(cx + 28.0, content_top + 24.0, card_w - 56.0, 36.0),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
            hint_text,
        )

        # Single primary action button (6px control radius, 36px tall)
        cta_label = tr("open")
        btn_font = QFont(self.font())
        btn_font.setPixelSize(13)
        btn_font.setWeight(QFont.Weight.Medium)
        painter.setFont(btn_font)
        text_w = float(painter.fontMetrics().horizontalAdvance(cta_label))
        btn_w = max(128.0, min(card_w - 64.0, text_w + 48.0))
        btn_h = 36.0
        bx = cx + (card_w - btn_w) * 0.5
        by = cy + 192.0
        btn_rect = QRectF(bx, by, btn_w, btn_h)
        self._empty_cta_rect = btn_rect

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(pal.accent_hover if self._empty_cta_hovered else pal.accent))
        painter.drawRoundedRect(btn_rect, 6.0, 6.0)
        painter.setPen(QColor(pal.accent_text))
        painter.drawText(btn_rect, Qt.AlignmentFlag.AlignCenter, cta_label)

        # Signature tactile mono keycaps + quiet .pdf format note
        key_font = QFont(default_mono_font_family())
        key_font.setPixelSize(11)
        key_font.setWeight(QFont.Weight.Medium)
        painter.setFont(key_font)
        fm = painter.fontMetrics()

        keys = ("⌘", "O") if sys.platform == "darwin" else ("Ctrl", "O")
        suffix = "  ·  .pdf"
        cap_h = 20.0
        cap_pad_x = 6.0
        cap_gap = 4.0
        cap_ws = [max(20.0, float(fm.horizontalAdvance(k)) + cap_pad_x * 2.0) for k in keys]
        suffix_w = float(fm.horizontalAdvance(suffix))
        total_w = sum(cap_ws) + cap_gap * (len(keys) - 1) + suffix_w
        kx = cx + (card_w - total_w) * 0.5
        ky = cy + 240.0

        for k_text, kw in zip(keys, cap_ws):
            k_rect = QRectF(kx, ky, kw, cap_h)
            painter.setPen(QPen(QColor(pal.empty_card_border), 1.0))
            painter.setBrush(QColor(pal.chip_bg))
            painter.drawRoundedRect(k_rect, 4.0, 4.0)
            painter.setPen(QColor(pal.text_primary))
            painter.drawText(k_rect, Qt.AlignmentFlag.AlignCenter, k_text)
            kx += kw + cap_gap

        painter.setPen(QColor(pal.text_secondary))
        painter.drawText(
            QRectF(kx, ky, suffix_w + 4.0, cap_h),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            suffix,
        )

    def _paint_page_annotations(self, painter: QPainter, page_idx: int) -> None:
        # Draw active PDF text selection (Drafting Cobalt translucent highlight)
        if self._text_sel_page == page_idx and self._text_sel_quads:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 94, 196, 64))
            for x0, y0, x1, y1 in self._text_sel_quads:
                rect = self.pdf_rect_to_viewport(page_idx, x0, y0, x1, y1)
                painter.drawRoundedRect(rect, 1.5, 1.5)

        annots = self._store.get_page_annotations(page_idx)
        for a in annots:
            if isinstance(a, HighlightAnnotation):
                self._draw_highlight(painter, a, is_eraser_target=(a.id == self._eraser_hover_id))
        if self._preview_highlight is not None and self._preview_highlight.page_idx == page_idx:
            self._draw_highlight(painter, self._preview_highlight, is_eraser_target=False)

        for a in annots:
            if isinstance(a, InkAnnotation):
                self._draw_ink(painter, a, is_eraser_target=(a.id == self._eraser_hover_id))
        if self._drawing_ink is not None and self._drawing_ink.page_idx == page_idx:
            self._draw_ink(painter, self._drawing_ink, is_eraser_target=False)

        for a in annots:
            if isinstance(a, FreeTextAnnotation):
                if self._editing_annot is not None and a.id == self._editing_annot.id:
                    continue
                self._draw_freetext(
                    painter,
                    a,
                    is_selected=(a.id == self._selected_annot_id),
                    is_eraser_target=(a.id == self._eraser_hover_id),
                )

    def _draw_highlight(
        self, painter: QPainter, annot: HighlightAnnotation, is_eraser_target: bool
    ) -> None:
        fill_color = (
            QColor(239, 68, 68, 125)
            if is_eraser_target
            else qcolor_with_alpha(annot.color, annot.opacity)
        )
        painter.setPen(
            QPen(QColor("#DC2626"), 1.5, Qt.PenStyle.DashLine)
            if is_eraser_target
            else Qt.PenStyle.NoPen
        )
        painter.setBrush(fill_color)
        for x0, y0, x1, y1 in annot.quads:
            rect = self.pdf_rect_to_viewport(annot.page_idx, x0, y0, x1, y1)
            painter.drawRoundedRect(rect, 2.0, 2.0)

    def _draw_ink(
        self, painter: QPainter, annot: InkAnnotation, is_eraser_target: bool
    ) -> None:
        if not annot.points:
            return
        vp_points = [
            self.pdf_to_viewport(annot.page_idx, px, py) for px, py in annot.points
        ]
        path = build_smooth_path(vp_points)
        opacity = 0.45 if annot.pen_type == "marker" else 1.0
        color = QColor("#EF4444") if is_eraser_target else qcolor_with_alpha(annot.color, opacity)
        cap = Qt.PenCapStyle.FlatCap if annot.pen_type == "marker" else Qt.PenCapStyle.RoundCap
        pen = QPen(color, max(1.0, annot.stroke_width * self._zoom), Qt.PenStyle.SolidLine, cap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _draw_freetext(
        self,
        painter: QPainter,
        annot: FreeTextAnnotation,
        is_selected: bool,
        is_eraser_target: bool,
    ) -> None:
        rect = self.pdf_rect_to_viewport(
            annot.page_idx, annot.x, annot.y, annot.x + annot.width, annot.y + annot.height
        )
        if is_eraser_target:
            painter.fillRect(rect, QColor(254, 226, 226, 170))
            painter.setPen(QPen(QColor("#DC2626"), 1.5, Qt.PenStyle.DashLine))
            painter.drawRect(rect)

        font = QFont(default_cjk_font_family())
        font.setPixelSize(max(8, int(round(annot.font_size * self._zoom))))
        painter.setFont(font)
        painter.setPen(QColor(annot.color))
        pad = 4.0 * self._zoom
        text_rect = rect.adjusted(pad, pad, -pad, -pad)
        opt = QTextOption(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        painter.drawText(text_rect, annot.text, opt)

        if is_selected and not is_eraser_target:
            accent = QColor(get_palette().paper_accent)
            painter.setPen(QPen(accent, 1.25, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(rect)

            left_h, right_h = self._get_textbox_handle_rects(annot)
            painter.setPen(QPen(accent, 1.5))
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(left_h)
            painter.drawEllipse(right_h)

    # ------------------------------------------------------------------
    # Qt Events: Native Pinch Gesture, Wheel, Keyboard, Mouse
    # ------------------------------------------------------------------
    def viewportEvent(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.NativeGesture and isinstance(event, QNativeGestureEvent):
            if event.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:
                factor = 1.0 + float(event.value())
                if 0.5 <= factor <= 2.0 and factor != 1.0:
                    self.set_zoom(
                        self._zoom * factor,
                        anchor_viewport_pos=event.position(),
                        debounce=True,
                    )
                event.accept()
                return True
        return super().viewportEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        zoom_mods = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier
        if event.modifiers() & zoom_mods:
            delta = event.angleDelta().y()
            if delta != 0:
                steps = max(-3.0, min(3.0, delta / 120.0))
                factor = 1.12 ** steps
                self.set_zoom(
                    self._zoom * factor,
                    anchor_viewport_pos=event.position(),
                    debounce=True,
                )
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pressed = True
            self._update_cursor()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self._selected_annot_id:
            if self.delete_selected_annotation():
                event.accept()
                return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_pressed = False
            self._update_cursor()
            event.accept()
            return
        super().keyReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._engine.is_open:
            hit = self.viewport_to_pdf(event.position())
            if hit is not None:
                tb = self._find_topmost_textbox(hit[0], hit[1], hit[2])
                if tb is not None:
                    self._text_drag_mode = None
                    self._text_drag_before = None
                    self._begin_text_editing(tb, is_new=False)
                    event.accept()
                    return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.MiddleButton or (
            event.button() == Qt.MouseButton.LeftButton and self._space_pressed
        ):
            self._is_panning = True
            self._pan_last_pos = event.position().toPoint()
            self._update_cursor()
            event.accept()
            return

        if not self._engine.is_open and event.button() == Qt.MouseButton.LeftButton:
            if self._empty_cta_rect.contains(event.position()):
                self.open_requested.emit()
                event.accept()
                return

        if event.button() != Qt.MouseButton.LeftButton or not self._engine.is_open:
            super().mousePressEvent(event)
            return

        if self._editing_annot is not None:
            self.commit_text_editing()
            event.accept()
            return

        vp_pos = event.position()

        # Resize handle hit check for selected textbox (works in SELECT & TEXT mode)
        if self._active_tool in (ToolType.SELECT, ToolType.TEXT):
            handle_hit = self._hit_textbox_handle(vp_pos)
            if handle_hit is not None:
                tb, mode = handle_hit
                pdf_pos = self.viewport_to_pdf(vp_pos, clamp_to_page=True)
                if pdf_pos is not None:
                    self._text_drag_mode = mode
                    self._text_drag_start_pt = (pdf_pos[1], pdf_pos[2])
                    self._text_drag_start_vp = vp_pos
                    self._text_drag_moved = True
                    self._text_click_should_edit = False
                    self._text_drag_before = tb.clone()
                    event.accept()
                    return

        pdf_hit = self.viewport_to_pdf(vp_pos)
        if pdf_hit is None:
            self._selected_annot_id = None
            self._emit_textbox_selection()
            self.viewport().update()
            return
        page_idx, pt_x, pt_y = pdf_hit

        # SELECT mode: drag textbox if hit, otherwise drag-select PDF page text
        if self._active_tool == ToolType.SELECT:
            tb = self._find_topmost_textbox(page_idx, pt_x, pt_y)
            if tb is not None:
                self.clear_text_selection()
                self._selected_annot_id = tb.id
                self._text_drag_mode = "move"
                self._text_drag_start_pt = (pt_x, pt_y)
                self._text_drag_start_vp = vp_pos
                self._text_drag_moved = False
                self._text_click_should_edit = False
                self._text_drag_before = tb.clone()
                self.viewport().setCursor(Qt.CursorShape.SizeAllCursor)
            else:
                self._selected_annot_id = None
                self.clear_text_selection()
                self._selecting_text = True
                self._text_sel_page = page_idx
                self._text_sel_start_pt = (pt_x, pt_y)
            self._emit_textbox_selection()
            self.viewport().update()
            event.accept()
            return

        # TEXT mode: drag existing textbox to move it, single-click to edit it, click empty to create
        if self._active_tool == ToolType.TEXT:
            existing = self._find_topmost_textbox(page_idx, pt_x, pt_y)
            if existing is not None:
                self._selected_annot_id = existing.id
                self._text_drag_mode = "move"
                self._text_drag_start_pt = (pt_x, pt_y)
                self._text_drag_start_vp = vp_pos
                self._text_drag_moved = False
                self._text_click_should_edit = True
                self._text_drag_before = existing.clone()
                self.viewport().setCursor(Qt.CursorShape.SizeAllCursor)
                self._emit_textbox_selection()
                self.viewport().update()
            else:
                style = self._tool_settings.get(ToolType.TEXT)
                page_w, page_h = self._engine.page_sizes[page_idx]
                default_w = min(200.0, max(self.MIN_TEXTBOX_WIDTH_PT, page_w - pt_x - 12.0))
                font_sz = max(8.0, style.width)
                init_h = measure_wrapped_text_height(" ", default_w, font_sz)
                new_tb = FreeTextAnnotation(
                    page_idx=page_idx,
                    x=max(4.0, min(pt_x, page_w - default_w - 4.0)),
                    y=max(4.0, min(pt_y, page_h - init_h - 4.0)),
                    width=default_w,
                    height=init_h,
                    text="",
                    color=style.color,
                    font_size=font_sz,
                )
                self._begin_text_editing(new_tb, is_new=True)
            event.accept()
            return

        # PEN_SOLID / PEN_MARKER mode
        if self._active_tool in (ToolType.PEN_SOLID, ToolType.PEN_MARKER):
            style = self._tool_settings.get(self._active_tool)
            is_marker = self._active_tool == ToolType.PEN_MARKER
            self._drawing_ink = InkAnnotation(
                page_idx=page_idx,
                color=style.color,
                opacity=0.45 if is_marker else 1.0,
                pen_type="marker" if is_marker else "solid",
                stroke_width=style.width,
                points=[(pt_x, pt_y)],
            )
            self.viewport().update()
            event.accept()
            return

        # HIGHLIGHT mode
        if self._active_tool == ToolType.HIGHLIGHT:
            self._highlight_page_idx = page_idx
            self._highlight_start_pt = (pt_x, pt_y)
            self._update_highlight_preview(page_idx, (pt_x, pt_y))
            event.accept()
            return

        # ERASER mode
        if self._active_tool == ToolType.ERASER:
            self._erasing_active = True
            self._erased_in_stroke = []
            self._erase_at(page_idx, pt_x, pt_y)
            event.accept()
            return

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        vp_pos = event.position()

        if self._is_panning:
            pos = vp_pos.toPoint()
            delta = pos - self._pan_last_pos
            self._pan_last_pos = pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
            return

        if not self._engine.is_open:
            hovered = self._empty_cta_rect.contains(vp_pos)
            if hovered != self._empty_cta_hovered:
                self._empty_cta_hovered = hovered
                self.viewport().setCursor(
                    Qt.CursorShape.PointingHandCursor if hovered else Qt.CursorShape.ArrowCursor
                )
                self.viewport().update()
            super().mouseMoveEvent(event)
            return

        # Text box move / horizontal resize
        if self._text_drag_mode is not None and self._text_drag_before is not None:
            if not self._text_drag_moved:
                dist_px = (vp_pos - self._text_drag_start_vp).manhattanLength()
                if dist_px >= self.DRAG_THRESHOLD_PX:
                    self._text_drag_moved = True
                else:
                    event.accept()
                    return

            tb = self._store.get(self._text_drag_before.id)
            if isinstance(tb, FreeTextAnnotation):
                pdf_pos = self.viewport_to_pdf(vp_pos, clamp_to_page=True)
                if pdf_pos is not None:
                    dx = pdf_pos[1] - self._text_drag_start_pt[0]
                    dy = pdf_pos[2] - self._text_drag_start_pt[1]
                    page_w, page_h = self._engine.page_sizes[tb.page_idx]
                    orig = self._text_drag_before

                    if self._text_drag_mode == "move":
                        tb.x = max(0.0, min(page_w - tb.width, orig.x + dx))
                        tb.y = max(0.0, min(page_h - tb.height, orig.y + dy))
                    elif self._text_drag_mode == "resize_right":
                        new_w = max(self.MIN_TEXTBOX_WIDTH_PT, min(page_w - orig.x, orig.width + dx))
                        tb.width = new_w
                        tb.height = measure_wrapped_text_height(tb.text, tb.width, tb.font_size)
                    elif self._text_drag_mode == "resize_left":
                        right_edge = orig.x + orig.width
                        new_x = max(0.0, min(right_edge - self.MIN_TEXTBOX_WIDTH_PT, orig.x + dx))
                        tb.x = new_x
                        tb.width = right_edge - new_x
                        tb.height = measure_wrapped_text_height(tb.text, tb.width, tb.font_size)

                    self.viewport().update()
            event.accept()
            return

        if self._selecting_text and self._text_sel_page is not None and self._text_sel_start_pt is not None:
            pdf_pos = self.viewport_to_pdf(vp_pos, clamp_to_page=True)
            if pdf_pos is not None and pdf_pos[0] == self._text_sel_page:
                chars = self._engine.get_page_chars(self._text_sel_page)
                quads, text = compute_char_text_selection(
                    chars, self._text_sel_start_pt, (pdf_pos[1], pdf_pos[2])
                )
                self._text_sel_quads = quads
                self._text_sel_text = text
                self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
                self.viewport().update()
            event.accept()
            return

        if self._drawing_ink is not None:
            pdf_pos = self.viewport_to_pdf(vp_pos, clamp_to_page=True)
            if pdf_pos is not None and pdf_pos[0] == self._drawing_ink.page_idx:
                self._drawing_ink.points.append((pdf_pos[1], pdf_pos[2]))
                self.viewport().update()
            event.accept()
            return

        if self._highlight_page_idx is not None and self._highlight_start_pt is not None:
            pdf_pos = self.viewport_to_pdf(vp_pos, clamp_to_page=True)
            if pdf_pos is not None and pdf_pos[0] == self._highlight_page_idx:
                self._update_highlight_preview(self._highlight_page_idx, (pdf_pos[1], pdf_pos[2]))
            event.accept()
            return

        if self._active_tool == ToolType.ERASER:
            pdf_hit = self.viewport_to_pdf(vp_pos)
            if pdf_hit is not None:
                if self._erasing_active:
                    self._erase_at(pdf_hit[0], pdf_hit[1], pdf_hit[2])
                else:
                    target = self._find_topmost_annotation(pdf_hit[0], pdf_hit[1], pdf_hit[2])
                    new_hover = target.id if target is not None else None
                    if new_hover != self._eraser_hover_id:
                        self._eraser_hover_id = new_hover
                        self.viewport().update()
            elif self._eraser_hover_id is not None:
                self._eraser_hover_id = None
                self.viewport().update()
            event.accept()
            return

        # Hover cursor hints over resize handles & draggable textboxes
        if self._active_tool in (ToolType.SELECT, ToolType.TEXT) and not self._space_pressed:
            if self._hit_textbox_handle(vp_pos) is not None:
                self.viewport().setCursor(Qt.CursorShape.SizeHorCursor)
            else:
                pdf_hit = self.viewport_to_pdf(vp_pos)
                if pdf_hit is not None and self._find_topmost_textbox(pdf_hit[0], pdf_hit[1], pdf_hit[2]) is not None:
                    self.viewport().setCursor(Qt.CursorShape.SizeAllCursor)
                elif (
                    self._active_tool == ToolType.SELECT
                    and pdf_hit is not None
                    and is_point_over_text(self._engine.get_page_chars(pdf_hit[0]), pdf_hit[1], pdf_hit[2])
                ):
                    self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
                else:
                    self._update_cursor()

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._is_panning and event.button() in (
            Qt.MouseButton.MiddleButton,
            Qt.MouseButton.LeftButton,
        ):
            self._is_panning = False
            self._update_cursor()
            event.accept()
            return

        if event.button() != Qt.MouseButton.LeftButton:
            super().mouseReleaseEvent(event)
            return

        # Finish textbox move/resize (or enter edit if it was a clean click in TEXT mode)
        if self._text_drag_mode is not None and self._text_drag_before is not None:
            tb = self._store.get(self._text_drag_before.id)
            before = self._text_drag_before
            was_moved = self._text_drag_moved
            should_edit = self._text_click_should_edit
            self._text_drag_mode = None
            self._text_drag_before = None
            self._text_drag_moved = False
            self._text_click_should_edit = False

            if isinstance(tb, FreeTextAnnotation):
                if was_moved and (
                    abs(tb.x - before.x) > 0.2
                    or abs(tb.y - before.y) > 0.2
                    or abs(tb.width - before.width) > 0.2
                    or abs(tb.height - before.height) > 0.2
                ):
                    self._undo.push_and_execute(
                        ModifyAnnotationCommand(self._store, before, tb),
                        already_executed=True,
                    )
                    self.annotations_modified.emit()
                elif not was_moved and should_edit:
                    self._begin_text_editing(tb, is_new=False)

            self._update_cursor()
            self.viewport().update()
            event.accept()
            return

        if self._selecting_text:
            self._selecting_text = False
            self.viewport().update()
            event.accept()
            return

        if self._drawing_ink is not None:
            ink = self._drawing_ink
            self._drawing_ink = None
            ink.points = simplify_points(ink.points, min_dist_pt=1.0)
            if ink.points:
                self._undo.push_and_execute(AddAnnotationCommand(self._store, ink))
                self.annotations_modified.emit()
            self.viewport().update()
            event.accept()
            return

        if self._highlight_page_idx is not None:
            hl = self._preview_highlight
            self._highlight_page_idx = None
            self._highlight_start_pt = None
            self._preview_highlight = None
            if hl is not None and hl.quads:
                self._undo.push_and_execute(AddAnnotationCommand(self._store, hl))
                self.annotations_modified.emit()
            self.viewport().update()
            event.accept()
            return

        if self._erasing_active:
            self._erasing_active = False
            erased = self._erased_in_stroke
            self._erased_in_stroke = []
            self._eraser_hover_id = None
            if erased:
                self._undo.push_and_execute(
                    BatchRemoveAnnotationsCommand(self._store, erased),
                    already_executed=True,
                )
                self.annotations_modified.emit()
            self.viewport().update()
            event.accept()
            return

        super().mouseReleaseEvent(event)

    def _update_highlight_preview(self, page_idx: int, end_pt: Tuple[float, float]) -> None:
        if self._highlight_start_pt is None:
            return
        chars = self._engine.get_page_chars(page_idx)
        style = self._tool_settings.get(ToolType.HIGHLIGHT)
        quads, is_snapped = compute_char_smart_highlight(
            chars,
            self._highlight_start_pt,
            end_pt,
            fallback_thickness_pt=style.width,
        )
        self._preview_highlight = HighlightAnnotation(
            page_idx=page_idx,
            color=style.color,
            opacity=0.38,
            quads=quads,
            is_snapped=is_snapped,
        )
        self.viewport().update()

    def _erase_at(self, page_idx: int, pt_x: float, pt_y: float) -> None:
        target = self._find_topmost_annotation(page_idx, pt_x, pt_y)
        if target is not None:
            removed = self._store.remove(target.id)
            if removed is not None:
                self._erased_in_stroke.append(removed)
                if self._selected_annot_id == removed.id:
                    self._selected_annot_id = None
                self.viewport().update()

    def contextMenuEvent(self, event) -> None:
        if self._active_tool == ToolType.SELECT and self._text_sel_text:
            menu = QMenu(self)
            copy_act = menu.addAction(tr("copy_action"))
            chosen = menu.exec(event.globalPos())
            if chosen == copy_act:
                self.copy_selected_text()
            event.accept()
            return
        super().contextMenuEvent(event)
