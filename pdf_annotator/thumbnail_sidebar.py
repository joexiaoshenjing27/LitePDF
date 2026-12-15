"""Virtualized, resizable multi-page thumbnail sidebar with live annotations and page management."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QTextOption,
)
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from annotations import (
    AnnotationStore,
    FreeTextAnnotation,
    HighlightAnnotation,
    InkAnnotation,
    build_smooth_path,
    qcolor_with_alpha,
)
from i18n import tr
from pdf_engine import PdfDocumentEngine
from theme import default_cjk_font_family, default_mono_font_family, get_palette, is_dark_theme


@dataclass(frozen=True)
class _ThumbCell:
    page_idx: int
    row: int
    col: int
    cell_rect: QRectF
    sheet_rect: QRectF
    label_rect: QRectF


class ThumbnailGridView(QAbstractScrollArea):
    """Virtualized thumbnail grid supporting 1-column to multi-column reflow, live annotations & drag reorder."""

    page_clicked = Signal(int)
    page_move_requested = Signal(int, int)  # (from_idx, to_final_idx)
    page_rotate_requested = Signal(int, int)  # (page_idx, delta_deg: +90 | -90)
    page_delete_requested = Signal(int)

    CELL_W = 160.0
    CELL_H = 200.0
    GAP_X = 12.0
    GAP_Y = 12.0
    PAD_X = 16.0
    PAD_Y = 16.0
    SHEET_MAX_W = 132.0
    SHEET_MAX_H = 160.0
    DRAG_THRESHOLD_PX = 6.0

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._engine = engine
        self._store = store

        self._cells: List[_ThumbCell] = []
        self._cols: int = 1
        self._rows: int = 0
        self._content_h: float = 0.0

        self._current_page: int = 0
        self._hover_idx: int = -1

        # Drag-to-reorder state
        self._press_idx: int = -1
        self._press_pos: QPointF = QPointF()
        self._dragging: bool = False
        self._drop_slot: int = -1  # 0..page_count insertion slot
        self._drag_cursor_vp: QPointF = QPointF()

        self._auto_scroll_timer = QTimer(self)
        self._auto_scroll_timer.setInterval(40)
        self._auto_scroll_timer.timeout.connect(self._on_auto_scroll_tick)

        self.setFrameShape(QAbstractScrollArea.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.verticalScrollBar().setSingleStep(36)
        self.verticalScrollBar().valueChanged.connect(self._on_scroll)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def column_count(self) -> int:
        return self._cols

    def reload_document(self) -> None:
        self._cancel_drag()
        self._hover_idx = -1
        self._current_page = 0 if self._engine.page_count > 0 else -1
        self._rebuild_grid()
        self.verticalScrollBar().setValue(0)
        self.viewport().update()

    def set_current_page(self, page_idx: int, ensure_visible: bool = True) -> None:
        if not (0 <= page_idx < self._engine.page_count):
            return
        self._current_page = page_idx
        if ensure_visible and 0 <= page_idx < len(self._cells):
            self._ensure_cell_visible(self._cells[page_idx])
        self.viewport().update()

    def refresh_annotations(self) -> None:
        self.viewport().update()

    def refresh_theme(self) -> None:
        self.viewport().update()

    # ------------------------------------------------------------------
    # Responsive Multi-Column Grid Layout
    # ------------------------------------------------------------------
    def _rebuild_grid(self) -> None:
        self._cells.clear()
        count = self._engine.page_count
        if not self._engine.is_open or count <= 0:
            self._cols = 1
            self._rows = 0
            self._content_h = 0.0
            self._update_scrollbar()
            return

        vp_w = max(140.0, float(self.viewport().width()))
        usable_w = max(self.CELL_W, vp_w - 2.0 * self.PAD_X)
        cols = max(1, int((usable_w + self.GAP_X) // (self.CELL_W + self.GAP_X)))
        self._cols = cols

        cell_w = min(self.CELL_W, usable_w) if cols == 1 else self.CELL_W
        grid_w = cols * cell_w + (cols - 1) * self.GAP_X
        origin_x = max(self.PAD_X, (vp_w - grid_w) * 0.5)

        sheet_box_w = min(self.SHEET_MAX_W, cell_w - 24.0)
        sheet_box_h = self.SHEET_MAX_H

        for idx in range(count):
            row = idx // cols
            col = idx % cols
            cx = origin_x + col * (cell_w + self.GAP_X)
            cy = self.PAD_Y + row * (self.CELL_H + self.GAP_Y)
            cell_rect = QRectF(cx, cy, cell_w, self.CELL_H)

            w_pt, h_pt = self._engine.page_sizes[idx]
            w_pt = max(1.0, float(w_pt))
            h_pt = max(1.0, float(h_pt))
            scale = min(sheet_box_w / w_pt, sheet_box_h / h_pt)
            sw = max(24.0, w_pt * scale)
            sh = max(24.0, h_pt * scale)
            sx = cx + (cell_w - sw) * 0.5
            sy = cy + 10.0 + (sheet_box_h - sh) * 0.5
            sheet_rect = QRectF(sx, sy, sw, sh)
            label_rect = QRectF(cx + 8.0, cy + 10.0 + sheet_box_h + 7.0, cell_w - 16.0, 22.0)

            self._cells.append(_ThumbCell(idx, row, col, cell_rect, sheet_rect, label_rect))

        self._rows = int(math.ceil(count / float(cols)))
        self._content_h = (
            self.PAD_Y * 2.0
            + self._rows * self.CELL_H
            + max(0, self._rows - 1) * self.GAP_Y
        )
        self._update_scrollbar()

    def _update_scrollbar(self) -> None:
        vp_h = self.viewport().height()
        v_max = max(0, int(round(self._content_h - vp_h)))
        self.verticalScrollBar().setPageStep(vp_h)
        self.verticalScrollBar().setRange(0, v_max)

    def _ensure_cell_visible(self, cell: _ThumbCell) -> None:
        sy = float(self.verticalScrollBar().value())
        vp_h = float(self.viewport().height())
        top = cell.cell_rect.top() - 8.0
        bottom = cell.cell_rect.bottom() + 8.0
        if top < sy:
            self.verticalScrollBar().setValue(max(0, int(round(top))))
        elif bottom > sy + vp_h:
            self.verticalScrollBar().setValue(max(0, int(round(bottom - vp_h))))

    def _visible_row_range(self) -> tuple[int, int]:
        if self._rows <= 0:
            return (-1, -1)
        sy = float(self.verticalScrollBar().value())
        vp_h = float(self.viewport().height())
        stride = self.CELL_H + self.GAP_Y
        first = max(0, int(math.floor((sy - self.PAD_Y) / stride)))
        last = min(self._rows - 1, int(math.floor((sy + vp_h - self.PAD_Y) / stride)))
        return (first, last)

    def _hit_cell(self, vp_pos: QPointF) -> int:
        doc_pos = QPointF(vp_pos.x(), vp_pos.y() + float(self.verticalScrollBar().value()))
        for cell in self._cells:
            if cell.cell_rect.contains(doc_pos):
                return cell.page_idx
        return -1

    def _compute_drop_slot(self, vp_pos: QPointF) -> int:
        n = len(self._cells)
        if n <= 0:
            return -1
        doc_x = vp_pos.x()
        doc_y = vp_pos.y() + float(self.verticalScrollBar().value())

        if self._cols == 1:
            for cell in self._cells:
                if doc_y < cell.cell_rect.center().y():
                    return cell.page_idx
            return n

        # Multi-column: locate target row then decide left/right half of column
        stride = self.CELL_H + self.GAP_Y
        row = max(0, min(self._rows - 1, int(math.floor((doc_y - self.PAD_Y) / stride))))
        row_start = row * self._cols
        row_end = min(n, row_start + self._cols)
        for idx in range(row_start, row_end):
            cell = self._cells[idx]
            if doc_x < cell.cell_rect.center().x():
                return idx
        return row_end

    def _cancel_drag(self) -> None:
        self._press_idx = -1
        self._dragging = False
        self._drop_slot = -1
        self._auto_scroll_timer.stop()
        self.viewport().unsetCursor()

    # ------------------------------------------------------------------
    # Painting (Virtualized Rows + Live Annotations + Insertion Indicator)
    # ------------------------------------------------------------------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rebuild_grid()
        self.viewport().update()

    def _on_scroll(self, _val: int) -> None:
        self.viewport().update()

    def paintEvent(self, event: QPaintEvent) -> None:
        pal = get_palette()
        dark = is_dark_theme()
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        painter.fillRect(self.viewport().rect(), QColor(pal.sidebar_bg))
        if not self._cells:
            return

        first_row, last_row = self._visible_row_range()
        if first_row < 0:
            return

        prefetch_first = max(0, first_row - 1)
        prefetch_last = min(self._rows - 1, last_row + 1)
        dpr = max(1.0, float(self.devicePixelRatioF()))
        sy = float(self.verticalScrollBar().value())

        # Prefetch off-screen neighbor rows lazily into thumbnail LRU cache
        for row in range(prefetch_first, prefetch_last + 1):
            if first_row <= row <= last_row:
                continue
            for col in range(self._cols):
                idx = row * self._cols + col
                if idx < len(self._cells):
                    if self._engine.get_cached_thumbnail(idx, 168, dpr) is None:
                        self._engine.render_thumbnail(idx, 168, dpr)

        start_idx = first_row * self._cols
        end_idx = min(len(self._cells), (last_row + 1) * self._cols)

        for idx in range(start_idx, end_idx):
            cell = self._cells[idx]
            self._paint_cell(painter, cell, sy, dpr, pal, dark)

        if self._dragging and self._drop_slot >= 0:
            self._paint_drop_indicator(painter, sy, pal)

    def _paint_cell(
        self,
        painter: QPainter,
        cell: _ThumbCell,
        sy: float,
        dpr: float,
        pal,
        dark: bool,
    ) -> None:
        idx = cell.page_idx
        cell_vp = cell.cell_rect.translated(0.0, -sy)
        sheet_vp = cell.sheet_rect.translated(0.0, -sy)
        label_vp = cell.label_rect.translated(0.0, -sy)

        is_active = idx == self._current_page
        is_hovered = idx == self._hover_idx and not self._dragging
        is_dragged = self._dragging and idx == self._press_idx

        painter.save()
        if is_dragged:
            painter.setOpacity(0.45)

        # Card halo backdrop (8px nested container radius)
        if is_active:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(pal.accent_tint))
            painter.drawRoundedRect(cell_vp, 8.0, 8.0)
        elif is_hovered:
            hover_fill = QColor(255, 255, 255, 16) if dark else QColor(28, 27, 26, 10)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(hover_fill)
            painter.drawRoundedRect(cell_vp, 8.0, 8.0)

        # Quiet neutral paper shadow on light desk; hairline rim on dark desk
        if not dark:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*pal.page_shadow_outer))
            painter.drawRoundedRect(sheet_vp.translated(0.0, 2.0).adjusted(-1.0, 0.0, 1.0, 1.5), 3.0, 3.0)
            painter.setBrush(QColor(*pal.page_shadow_inner))
            painter.drawRoundedRect(sheet_vp.translated(0.0, 1.0), 2.0, 2.0)

        # Crisp pure-white archival mini paper
        painter.fillRect(sheet_vp, QColor("#FFFFFF"))

        thumb = self._engine.get_cached_thumbnail(idx, 168, dpr)
        if thumb is None:
            thumb = self._engine.render_thumbnail(idx, 168, dpr)
        if thumb is not None:
            painter.drawImage(sheet_vp, thumb)

        # Live vector annotations overlaid onto mini sheet
        self._paint_mini_annotations(painter, idx, sheet_vp)

        # Sheet perimeter or active accent selection ring
        if is_active:
            painter.setPen(QPen(QColor(pal.accent), 2.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(sheet_vp.adjusted(-1.0, -1.0, 1.0, 1.0), 3.0, 3.0)
        else:
            painter.setPen(QPen(QColor(pal.page_border), 1.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(sheet_vp)

        # Centered tabular monospace page number
        num_text = str(idx + 1)
        font = QFont(default_mono_font_family())
        font.setPixelSize(11)
        font.setWeight(QFont.Weight.DemiBold if is_active else QFont.Weight.Normal)
        painter.setFont(font)

        if is_active:
            tw = float(painter.fontMetrics().horizontalAdvance(num_text))
            pw = max(24.0, tw + 12.0)
            ph = 20.0
            pill = QRectF(
                label_vp.center().x() - pw * 0.5,
                label_vp.center().y() - ph * 0.5,
                pw,
                ph,
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(pal.accent))
            painter.drawRoundedRect(pill, 4.0, 4.0)
            painter.setPen(QColor(pal.accent_text))
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, num_text)
        else:
            painter.setPen(QColor(pal.text_secondary))
            painter.drawText(label_vp, Qt.AlignmentFlag.AlignCenter, num_text)

        painter.restore()

    def _paint_mini_annotations(
        self, painter: QPainter, page_idx: int, sheet_vp: QRectF
    ) -> None:
        annots = self._store.get_page_annotations(page_idx)
        if not annots or page_idx >= len(self._engine.page_sizes):
            return
        w_pt, h_pt = self._engine.page_sizes[page_idx]
        if w_pt <= 0.0 or h_pt <= 0.0:
            return
        sx = sheet_vp.width() / w_pt
        sy = sheet_vp.height() / h_pt

        painter.save()
        painter.setClipRect(sheet_vp)

        for a in annots:
            if isinstance(a, HighlightAnnotation):
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(qcolor_with_alpha(a.color, a.opacity))
                for x0, y0, x1, y1 in a.quads:
                    r = QRectF(
                        sheet_vp.x() + x0 * sx,
                        sheet_vp.y() + y0 * sy,
                        max(1.0, (x1 - x0) * sx),
                        max(1.0, (y1 - y0) * sy),
                    )
                    painter.drawRoundedRect(r, 1.0, 1.0)

        for a in annots:
            if isinstance(a, InkAnnotation) and a.points:
                pts = [QPointF(sheet_vp.x() + px * sx, sheet_vp.y() + py * sy) for px, py in a.points]
                path = build_smooth_path(pts)
                opacity = 0.45 if a.pen_type == "marker" else 1.0
                cap = Qt.PenCapStyle.FlatCap if a.pen_type == "marker" else Qt.PenCapStyle.RoundCap
                pen = QPen(
                    qcolor_with_alpha(a.color, opacity),
                    max(0.8, a.stroke_width * sx),
                    Qt.PenStyle.SolidLine,
                    cap,
                    Qt.PenJoinStyle.RoundJoin,
                )
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawPath(path)

        for a in annots:
            if isinstance(a, FreeTextAnnotation) and a.text.strip():
                r = QRectF(
                    sheet_vp.x() + a.x * sx,
                    sheet_vp.y() + a.y * sy,
                    max(4.0, a.width * sx),
                    max(4.0, a.height * sy),
                )
                px_sz = max(3, int(round(a.font_size * sx)))
                font = QFont(default_cjk_font_family())
                font.setPixelSize(px_sz)
                painter.setFont(font)
                painter.setPen(QColor(a.color))
                opt = QTextOption(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
                painter.drawText(r, a.text, opt)

        painter.restore()

    def _paint_drop_indicator(self, painter: QPainter, sy: float, pal) -> None:
        slot = self._drop_slot
        n = len(self._cells)
        if n <= 0 or slot < 0:
            return

        accent = QColor(pal.accent)
        painter.setPen(QPen(accent, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(accent)

        if self._cols == 1:
            if slot < n:
                ref = self._cells[slot].cell_rect.translated(0.0, -sy)
                y = ref.top() - self.GAP_Y * 0.5
            else:
                ref = self._cells[n - 1].cell_rect.translated(0.0, -sy)
                y = ref.bottom() + self.GAP_Y * 0.5
            x0 = ref.left() + 8.0
            x1 = ref.right() - 8.0
            painter.drawLine(QPointF(x0, y), QPointF(x1, y))
            painter.drawEllipse(QPointF(x0, y), 3.5, 3.5)
            painter.drawEllipse(QPointF(x1, y), 3.5, 3.5)
        else:
            if slot < n and (slot % self._cols) != 0:
                ref = self._cells[slot].cell_rect.translated(0.0, -sy)
                x = ref.left() - self.GAP_X * 0.5
            elif slot < n:
                ref = self._cells[slot].cell_rect.translated(0.0, -sy)
                x = ref.left() - self.GAP_X * 0.35
            else:
                ref = self._cells[n - 1].cell_rect.translated(0.0, -sy)
                x = ref.right() + self.GAP_X * 0.35
            y0 = ref.top() + 10.0
            y1 = ref.bottom() - 28.0
            painter.drawLine(QPointF(x, y0), QPointF(x, y1))
            painter.drawEllipse(QPointF(x, y0), 3.5, 3.5)
            painter.drawEllipse(QPointF(x, y1), 3.5, 3.5)

    # ------------------------------------------------------------------
    # Mouse & Context Menu Interaction
    # ------------------------------------------------------------------
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            idx = self._hit_cell(event.position())
            if idx >= 0:
                self._press_idx = idx
                self._press_pos = event.position()
                self._dragging = False
                self._drop_slot = -1
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        if self._press_idx >= 0 and (event.buttons() & Qt.MouseButton.LeftButton):
            self._drag_cursor_vp = pos
            if not self._dragging:
                if (pos - self._press_pos).manhattanLength() >= self.DRAG_THRESHOLD_PX:
                    self._dragging = True
                    self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            if self._dragging:
                self._drop_slot = self._compute_drop_slot(pos)
                if pos.y() < 28.0 or pos.y() > float(self.viewport().height()) - 28.0:
                    if not self._auto_scroll_timer.isActive():
                        self._auto_scroll_timer.start()
                else:
                    self._auto_scroll_timer.stop()
                self.viewport().update()
            event.accept()
            return

        new_hover = self._hit_cell(pos)
        if new_hover != self._hover_idx:
            self._hover_idx = new_hover
            self.viewport().setCursor(
                Qt.CursorShape.PointingHandCursor if new_hover >= 0 else Qt.CursorShape.ArrowCursor
            )
            self.viewport().update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press_idx >= 0:
            src_idx = self._press_idx
            was_dragging = self._dragging
            slot = self._drop_slot
            self._cancel_drag()

            if was_dragging and slot >= 0 and self._engine.page_count > 1:
                to_final = slot - 1 if slot > src_idx else slot
                to_final = max(0, min(self._engine.page_count - 1, to_final))
                if to_final != src_idx:
                    self.page_move_requested.emit(src_idx, to_final)
            else:
                self._current_page = src_idx
                self.page_clicked.emit(src_idx)

            self.viewport().update()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event) -> None:
        if self._hover_idx != -1:
            self._hover_idx = -1
            self.viewport().update()
        super().leaveEvent(event)

    def _on_auto_scroll_tick(self) -> None:
        if not self._dragging:
            self._auto_scroll_timer.stop()
            return
        y = self._drag_cursor_vp.y()
        vp_h = float(self.viewport().height())
        sb = self.verticalScrollBar()
        if y < 28.0:
            sb.setValue(sb.value() - 18)
            self._drop_slot = self._compute_drop_slot(self._drag_cursor_vp)
            self.viewport().update()
        elif y > vp_h - 28.0:
            sb.setValue(sb.value() + 18)
            self._drop_slot = self._compute_drop_slot(self._drag_cursor_vp)
            self.viewport().update()

    def contextMenuEvent(self, event) -> None:
        if not self._engine.is_open or self._engine.page_count <= 0:
            return
        vp_pos = self.viewport().mapFrom(self, event.pos())
        idx = self._hit_cell(QPointF(vp_pos))
        if idx < 0:
            return

        self._current_page = idx
        self.page_clicked.emit(idx)
        self.viewport().update()

        menu = QMenu(self)
        act_ccw = menu.addAction(tr("page_rotate_ccw"))
        act_cw = menu.addAction(tr("page_rotate_cw"))
        menu.addSeparator()
        act_del = menu.addAction(tr("page_delete"))
        act_del.setEnabled(self._engine.page_count > 1)

        chosen = menu.exec(event.globalPos())
        if chosen == act_ccw:
            self.page_rotate_requested.emit(idx, -90)
        elif chosen == act_cw:
            self.page_rotate_requested.emit(idx, 90)
        elif chosen == act_del:
            self.page_delete_requested.emit(idx)
        event.accept()


class ThumbnailSidebar(QFrame):
    """Resizable left sidebar container pairing a compact Pages header with ThumbnailGridView."""

    page_clicked = Signal(int)
    page_move_requested = Signal(int, int)
    page_rotate_requested = Signal(int, int)
    page_delete_requested = Signal(int)

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ThumbnailSidebar")
        self.setMinimumWidth(168)
        self.setMaximumWidth(580)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame(self)
        header.setObjectName("SidebarHeader")
        header.setFixedHeight(36)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(16, 0, 16, 0)
        h_layout.setSpacing(8)

        self.title_label = QLabel(tr("sidebar_pages"), header)
        self.title_label.setObjectName("SidebarTitle")
        self.count_pill = QLabel("0", header)
        self.count_pill.setObjectName("SidebarCountPill")
        h_layout.addWidget(self.title_label)
        h_layout.addStretch(1)
        h_layout.addWidget(self.count_pill)
        root.addWidget(header)

        self.grid = ThumbnailGridView(engine, store, self)
        self.grid.page_clicked.connect(self.page_clicked.emit)
        self.grid.page_move_requested.connect(self.page_move_requested.emit)
        self.grid.page_rotate_requested.connect(self.page_rotate_requested.emit)
        self.grid.page_delete_requested.connect(self.page_delete_requested.emit)
        root.addWidget(self.grid, stretch=1)

        self._engine = engine

    def reload_document(self) -> None:
        self.count_pill.setText(str(self._engine.page_count))
        self.grid.reload_document()

    def set_current_page(self, page_idx: int, ensure_visible: bool = True) -> None:
        self.grid.set_current_page(page_idx, ensure_visible=ensure_visible)

    def refresh_annotations(self) -> None:
        self.grid.refresh_annotations()

    def refresh_theme(self) -> None:
        self.grid.refresh_theme()

    def retranslate_ui(self) -> None:
        self.title_label.setText(tr("sidebar_pages"))
