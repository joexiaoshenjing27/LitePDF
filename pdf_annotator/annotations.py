"""Annotation data models (72 DPI PDF logical coordinates), hit-testing, smoothing, and tool state."""

from __future__ import annotations

import copy
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QFont, QPainterPath, QTextDocument, QTextOption

from theme import default_cjk_font_family


class ToolType(str, Enum):
    SELECT = "select"
    TEXT = "text"
    PEN_SOLID = "pen_solid"
    PEN_MARKER = "pen_marker"
    HIGHLIGHT = "highlight"
    ERASER = "eraser"


PRESET_COLORS: List[Tuple[str, str]] = [
    ("Black", "#111827"),
    ("Red", "#EF4444"),
    ("Blue", "#2563EB"),
    ("Green", "#16A34A"),
    ("Yellow", "#FACC15"),
]


def new_annot_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class AnnotationBase:
    """Base class for all annotations stored strictly in 72 DPI PDF page points."""

    id: str = field(default_factory=new_annot_id)
    page_idx: int = 0
    color: str = "#111827"
    opacity: float = 1.0

    def clone(self) -> "AnnotationBase":
        return copy.deepcopy(self)


@dataclass
class FreeTextAnnotation(AnnotationBase):
    """Resizable multi-line text box annotation in PDF logical points."""

    x: float = 0.0
    y: float = 0.0
    width: float = 180.0
    height: float = 28.0
    text: str = ""
    font_size: float = 10.0

    @property
    def rect(self) -> Tuple[float, float, float, float]:
        return (self.x, self.y, self.x + self.width, self.y + self.height)


@dataclass
class InkAnnotation(AnnotationBase):
    """Freehand vector stroke (Solid Pen or Semi-transparent Marker)."""

    pen_type: str = "solid"  # "solid" | "marker"
    stroke_width: float = 2.5
    points: List[Tuple[float, float]] = field(default_factory=list)


@dataclass
class HighlightAnnotation(AnnotationBase):
    """Text-snapped or horizontally-locked fallback highlight rectangles."""

    quads: List[Tuple[float, float, float, float]] = field(default_factory=list)
    is_snapped: bool = True
    opacity: float = 0.38


@dataclass
class ToolStyle:
    color: str
    width: float  # stroke width (pt) or font size (pt)


class ToolSettings:
    """Independently remembers color & width/size for each pen/tool type."""

    def __init__(self) -> None:
        self._styles: Dict[ToolType, ToolStyle] = {
            ToolType.PEN_SOLID: ToolStyle(color="#EF4444", width=2.5),
            ToolType.PEN_MARKER: ToolStyle(color="#2563EB", width=10.0),
            ToolType.HIGHLIGHT: ToolStyle(color="#FACC15", width=12.0),
            ToolType.TEXT: ToolStyle(color="#111827", width=10.0),
        }
        self.last_pen_tool: ToolType = ToolType.PEN_SOLID

    def get(self, tool: ToolType) -> ToolStyle:
        if tool not in self._styles:
            return ToolStyle(color="#111827", width=2.5)
        return self._styles[tool]

    def set_color(self, tool: ToolType, color: str) -> None:
        if tool in self._styles:
            self._styles[tool].color = color

    def set_width(self, tool: ToolType, width: float) -> None:
        if tool in self._styles:
            if tool == ToolType.TEXT:
                self._styles[tool].width = max(8.0, min(28.0, float(width)))
            else:
                self._styles[tool].width = max(1.0, min(16.0, float(width)))


class AnnotationStore:
    """In-memory per-page annotation repository."""

    def __init__(self) -> None:
        self._by_page: Dict[int, List[AnnotationBase]] = {}
        self._by_id: Dict[str, AnnotationBase] = {}

    def clear(self) -> None:
        self._by_page.clear()
        self._by_id.clear()

    def add(self, annot: AnnotationBase) -> None:
        if annot.id in self._by_id:
            self.replace(annot)
            return
        self._by_page.setdefault(annot.page_idx, []).append(annot)
        self._by_id[annot.id] = annot

    def remove(self, annot_id: str) -> Optional[AnnotationBase]:
        annot = self._by_id.pop(annot_id, None)
        if annot is None:
            return None
        page_list = self._by_page.get(annot.page_idx)
        if page_list is not None:
            self._by_page[annot.page_idx] = [a for a in page_list if a.id != annot_id]
        return annot

    def replace(self, annot: AnnotationBase) -> Optional[AnnotationBase]:
        old = self._by_id.get(annot.id)
        if old is None:
            self.add(annot)
            return None
        if old.page_idx != annot.page_idx:
            self.remove(old.id)
            self.add(annot)
            return old
        page_list = self._by_page.get(annot.page_idx, [])
        for i, item in enumerate(page_list):
            if item.id == annot.id:
                page_list[i] = annot
                break
        self._by_id[annot.id] = annot
        return old

    def get(self, annot_id: str) -> Optional[AnnotationBase]:
        return self._by_id.get(annot_id)

    def get_page_annotations(self, page_idx: int) -> List[AnnotationBase]:
        return self._by_page.get(page_idx, [])

    def all_annotations(self) -> List[AnnotationBase]:
        result: List[AnnotationBase] = []
        for page_idx in sorted(self._by_page.keys()):
            result.extend(self._by_page[page_idx])
        return result

    def _rebuild_by_page(self) -> None:
        rebuilt: Dict[int, List[AnnotationBase]] = {}
        for page_idx in sorted(self._by_page.keys()):
            for annot in self._by_page[page_idx]:
                rebuilt.setdefault(annot.page_idx, []).append(annot)
        self._by_page = rebuilt

    def move_page(self, from_idx: int, to_idx: int) -> None:
        """Remap page_idx across all stored annotations when a page moves from_idx -> to_idx."""
        if from_idx == to_idx:
            return
        for annot in self._by_id.values():
            p = annot.page_idx
            if p == from_idx:
                annot.page_idx = to_idx
            elif from_idx < to_idx and from_idx < p <= to_idx:
                annot.page_idx = p - 1
            elif to_idx < from_idx and to_idx <= p < from_idx:
                annot.page_idx = p + 1
        self._rebuild_by_page()

    def remove_page(self, page_idx: int) -> List[AnnotationBase]:
        """Remove all annotations on page_idx (returning clones) and shift subsequent pages down."""
        removed = [a.clone() for a in self._by_page.pop(page_idx, [])]
        for a in removed:
            self._by_id.pop(a.id, None)
        for annot in self._by_id.values():
            if annot.page_idx > page_idx:
                annot.page_idx -= 1
        self._rebuild_by_page()
        return removed

    def insert_page(self, page_idx: int, annots: Sequence[AnnotationBase]) -> None:
        """Shift pages >= page_idx up by 1 and restore cloned annotations onto page_idx."""
        for annot in self._by_id.values():
            if annot.page_idx >= page_idx:
                annot.page_idx += 1
        self._rebuild_by_page()
        for item in annots:
            cloned = item.clone()
            cloned.page_idx = page_idx
            self.add(cloned)

    def replace_page_annotations(
        self, page_idx: int, annots: Sequence[AnnotationBase]
    ) -> List[AnnotationBase]:
        """Replace all annotations on page_idx and return clones of the previous annotations."""
        previous = [a.clone() for a in self._by_page.pop(page_idx, [])]
        for a in previous:
            self._by_id.pop(a.id, None)
        for item in annots:
            cloned = item.clone()
            cloned.page_idx = page_idx
            self.add(cloned)
        return previous


def rotate_annotation_90(
    annot: AnnotationBase, old_w: float, old_h: float, delta_deg: int
) -> AnnotationBase:
    """Transform a 72 DPI annotation by +90 (CW) or -90 (CCW) degrees on an (old_w, old_h) page."""
    norm = delta_deg % 360
    if norm not in (90, 270):
        return annot.clone()

    cw = norm == 90
    new_w, new_h = float(old_h), float(old_w)

    def xform(x: float, y: float) -> Tuple[float, float]:
        if cw:
            return (float(old_h) - y, x)
        return (y, float(old_w) - x)

    out = annot.clone()
    if isinstance(out, InkAnnotation):
        out.points = [xform(px, py) for px, py in out.points]
    elif isinstance(out, HighlightAnnotation):
        new_quads: List[Tuple[float, float, float, float]] = []
        for x0, y0, x1, y1 in out.quads:
            ax, ay = xform(x0, y0)
            bx, by = xform(x1, y1)
            new_quads.append((min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)))
        out.quads = new_quads
    elif isinstance(out, FreeTextAnnotation):
        cx = out.x + out.width * 0.5
        cy = out.y + out.height * 0.5
        ncx, ncy = xform(cx, cy)
        out.x = max(0.0, min(max(0.0, new_w - out.width), ncx - out.width * 0.5))
        out.y = max(0.0, min(max(0.0, new_h - out.height), ncy - out.height * 0.5))
    return out


# ----------------------------------------------------------------------
# Geometry, Smoothing, Text-Height Measurement & Smart Highlight Helpers
# ----------------------------------------------------------------------
def measure_wrapped_text_height(
    text: str,
    width_pt: float,
    font_size_pt: float = 13.0,
    font_family: Optional[str] = None,
    padding_pt: float = 4.0,
) -> float:
    """Measure wrapped height of text in PDF logical points (72 DPI invariant)."""
    doc = QTextDocument()
    doc.setDocumentMargin(padding_pt)
    font = QFont(font_family or default_cjk_font_family())
    font.setPixelSize(max(8, int(round(font_size_pt))))
    doc.setDefaultFont(font)
    opt = QTextOption()
    opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    doc.setDefaultTextOption(opt)
    doc.setTextWidth(max(24.0, float(width_pt)))
    doc.setPlainText(text if text else " ")
    h = float(doc.size().height())
    min_h = font_size_pt * 1.4 + padding_pt * 2.0
    return max(min_h, h)


def simplify_points(
    points: Sequence[Tuple[float, float]], min_dist_pt: float = 1.2
) -> List[Tuple[float, float]]:
    """Filter overly dense consecutive samples to keep Bezier curves smooth & compact."""
    if len(points) <= 2:
        return list(points)
    out = [points[0]]
    min_sq = min_dist_pt * min_dist_pt
    for pt in points[1:-1]:
        dx = pt[0] - out[-1][0]
        dy = pt[1] - out[-1][1]
        if dx * dx + dy * dy >= min_sq:
            out.append(pt)
    out.append(points[-1])
    return out


def build_smooth_path(points: Sequence[QPointF]) -> QPainterPath:
    """Build a quadratic-Bezier midpoint-smoothed QPainterPath from sampled points."""
    path = QPainterPath()
    n = len(points)
    if n == 0:
        return path
    path.moveTo(points[0])
    if n == 1:
        path.lineTo(points[0] + QPointF(0.1, 0.1))
        return path
    if n == 2:
        path.lineTo(points[1])
        return path

    for i in range(1, n - 1):
        mid = QPointF(
            (points[i].x() + points[i + 1].x()) * 0.5,
            (points[i].y() + points[i + 1].y()) * 0.5,
        )
        path.quadTo(points[i], mid)
    path.lineTo(points[-1])
    return path


def _point_to_segment_dist(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> float:
    dx = x2 - x1
    dy = y2 - y1
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / seg_len_sq))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def hit_test_annotation(
    annot: AnnotationBase, pt_x: float, pt_y: float, tolerance_pt: float = 6.0
) -> bool:
    """Return True if (pt_x, pt_y) in PDF coordinates hits the annotation."""
    if isinstance(annot, FreeTextAnnotation):
        x0, y0, x1, y1 = annot.rect
        return (
            (x0 - tolerance_pt) <= pt_x <= (x1 + tolerance_pt)
            and (y0 - tolerance_pt) <= pt_y <= (y1 + tolerance_pt)
        )

    if isinstance(annot, HighlightAnnotation):
        for x0, y0, x1, y1 in annot.quads:
            if (
                (x0 - tolerance_pt) <= pt_x <= (x1 + tolerance_pt)
                and (y0 - tolerance_pt) <= pt_y <= (y1 + tolerance_pt)
            ):
                return True
        return False

    if isinstance(annot, InkAnnotation):
        pts = annot.points
        if not pts:
            return False
        hit_r = max(tolerance_pt, annot.stroke_width * 0.6 + 3.0)
        if len(pts) == 1:
            return math.hypot(pt_x - pts[0][0], pt_y - pts[0][1]) <= hit_r
        for i in range(len(pts) - 1):
            if _point_to_segment_dist(pt_x, pt_y, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) <= hit_r:
                return True
        return False

    return False


def compute_smart_highlight_quads(
    words: Sequence[Tuple],
    start_pt: Tuple[float, float],
    end_pt: Tuple[float, float],
    fallback_thickness_pt: float = 14.0,
) -> Tuple[List[Tuple[float, float, float, float]], bool]:
    """Compute text-line snapped highlight quads, or horizontally locked fallback strip.

    `words` comes from PyMuPDF `page.get_text("words")`:
      (x0, y0, x1, y1, word_text, block_no, line_no, word_no)

    Returns:
      (quads, is_snapped)
    """
    sx, sy = start_pt
    ex, ey = end_pt

    if words:
        # Sort words in visual reading order: top-to-bottom by line, left-to-right
        indexed = list(enumerate(words))
        # Group into visual lines first for clean multi-line drag selection
        sorted_words = sorted(words, key=lambda w: (w[5], w[6], w[0]))

        def find_nearest_word_idx(px: float, py: float, max_dist: float = 12.0) -> Optional[int]:
            best_i: Optional[int] = None
            best_d = max_dist
            for i, w in enumerate(sorted_words):
                x0, y0, x1, y1 = w[0], w[1], w[2], w[3]
                dx = max(x0 - px, 0.0, px - x1)
                dy = max(y0 - py, 0.0, py - y1)
                d = math.hypot(dx, dy)
                if d <= best_d:
                    best_d = d
                    best_i = i
            return best_i

        matched_words: List[Tuple] = []
        i_start = find_nearest_word_idx(sx, sy, max_dist=10.0)
        i_end = find_nearest_word_idx(ex, ey, max_dist=10.0)

        if i_start is not None and i_end is not None:
            lo, hi = (i_start, i_end) if i_start <= i_end else (i_end, i_start)
            matched_words = sorted_words[lo : hi + 1]
        else:
            # Box intersection fallback for drags starting/ending in margins
            rx0, rx1 = min(sx, ex), max(sx, ex)
            ry0, ry1 = min(sy, ey), max(sy, ey)
            # Ensure non-zero height for horizontal sweeps
            if ry1 - ry0 < 4.0:
                mid_y = (ry0 + ry1) * 0.5
                ry0, ry1 = mid_y - 3.0, mid_y + 3.0
            for w in sorted_words:
                wx0, wy0, wx1, wy1 = w[0], w[1], w[2], w[3]
                if wx1 >= rx0 and wx0 <= rx1 and wy1 >= ry0 and wy0 <= ry1:
                    matched_words.append(w)

        if matched_words:
            # Group matched words by line (block_no, line_no) and merge contiguous segments
            lines: Dict[Tuple[int, int], List[Tuple]] = {}
            for w in matched_words:
                key = (int(w[5]), int(w[6]))
                lines.setdefault(key, []).append(w)

            quads: List[Tuple[float, float, float, float]] = []
            for key in sorted(lines.keys(), key=lambda k: min(w[1] for w in lines[k])):
                line_words = sorted(lines[key], key=lambda w: w[0])
                line_y0 = min(float(w[1]) for w in line_words)
                line_y1 = max(float(w[3]) for w in line_words)
                pad_y = max(0.8, (line_y1 - line_y0) * 0.06)

                cur_x0 = float(line_words[0][0])
                cur_x1 = float(line_words[0][2])
                gap_limit = max(18.0, (line_y1 - line_y0) * 1.8)

                for w in line_words[1:]:
                    wx0, wx1 = float(w[0]), float(w[2])
                    if wx0 - cur_x1 <= gap_limit:
                        cur_x1 = max(cur_x1, wx1)
                    else:
                        quads.append((cur_x0, line_y0 - pad_y, cur_x1, line_y1 + pad_y))
                        cur_x0, cur_x1 = wx0, wx1
                quads.append((cur_x0, line_y0 - pad_y, cur_x1, line_y1 + pad_y))

            if quads:
                return (quads, True)

    # Scanned / image-only fallback: horizontally-locked smooth highlight bar
    half_h = max(6.0, float(fallback_thickness_pt) * 0.65)
    x0, x1 = min(sx, ex), max(sx, ex)
    if x1 - x0 < 4.0:
        x1 = x0 + 4.0
    return ([(x0, sy - half_h, x1, sy + half_h)], False)


def qcolor_with_alpha(hex_color: str, opacity: float) -> QColor:
    c = QColor(hex_color)
    c.setAlphaF(max(0.0, min(1.0, float(opacity))))
    return c


def is_point_over_text(
    chars: Sequence[Tuple[float, float, float, float, str, int, int]],
    pt_x: float,
    pt_y: float,
    pad: float = 2.0,
) -> bool:
    """Return True if PDF logical point (pt_x, pt_y) hovers over any character glyph."""
    for x0, y0, x1, y1, _c, _b, _l in chars:
        if (x0 - pad) <= pt_x <= (x1 + pad) and (y0 - pad) <= pt_y <= (y1 + pad):
            return True
    return False


def compute_char_text_selection(
    chars: Sequence[Tuple[float, float, float, float, str, int, int]],
    start_pt: Tuple[float, float],
    end_pt: Tuple[float, float],
) -> Tuple[List[Tuple[float, float, float, float]], str]:
    """Compute character-accurate PDF text selection rectangles and copyable string."""
    if not chars:
        return ([], "")

    sx, sy = start_pt
    ex, ey = end_pt

    def nearest_char_idx(px: float, py: float, max_y_dist: float = 14.0) -> Optional[int]:
        best_i: Optional[int] = None
        best_score = float("inf")
        for i, (x0, y0, x1, y1, _c, _b, _l) in enumerate(chars):
            dy = max(y0 - py, 0.0, py - y1)
            if dy > max_y_dist:
                continue
            dx = max(x0 - px, 0.0, px - x1)
            # Prioritize same-line match strongly over horizontal distance
            score = dy * 10.0 + dx
            if score < best_score:
                best_score = score
                best_i = i
        return best_i

    i_start = nearest_char_idx(sx, sy)
    i_end = nearest_char_idx(ex, ey)

    selected: List[Tuple[float, float, float, float, str, int, int]] = []
    if i_start is not None and i_end is not None:
        lo, hi = (i_start, i_end) if i_start <= i_end else (i_end, i_start)
        selected = list(chars[lo : hi + 1])
    else:
        rx0, rx1 = min(sx, ex), max(sx, ex)
        ry0, ry1 = min(sy, ey), max(sy, ey)
        for ch in chars:
            cx = (ch[0] + ch[2]) * 0.5
            cy = (ch[1] + ch[3]) * 0.5
            if rx0 <= cx <= rx1 and ry0 <= cy <= ry1:
                selected.append(ch)

    if not selected:
        return ([], "")

    # Group by (block_no, line_no) in reading order
    quads: List[Tuple[float, float, float, float]] = []
    line_texts: List[str] = []
    cur_key = (selected[0][5], selected[0][6])
    cur_chars: List[Tuple[float, float, float, float, str, int, int]] = []

    def flush_line(items: List[Tuple[float, float, float, float, str, int, int]]) -> None:
        if not items:
            return
        x0 = min(c[0] for c in items)
        y0 = min(c[1] for c in items)
        x1 = max(c[2] for c in items)
        y1 = max(c[3] for c in items)
        quads.append((x0, y0, x1, y1))
        line_texts.append("".join(c[4] for c in items))

    for ch in selected:
        key = (ch[5], ch[6])
        if key != cur_key:
            flush_line(cur_chars)
            cur_key = key
            cur_chars = [ch]
        else:
            cur_chars.append(ch)
    flush_line(cur_chars)

    return (quads, "\n".join(line_texts))


def compute_char_smart_highlight(
    chars: Sequence[Tuple[float, float, float, float, str, int, int]],
    start_pt: Tuple[float, float],
    end_pt: Tuple[float, float],
    fallback_thickness_pt: float = 14.0,
) -> Tuple[List[Tuple[float, float, float, float]], bool]:
    """Character-accurate smart highlight matching text-selection behavior.

    Highlights exactly from the character under start_pt to the character under end_pt
    (supporting single Chinese characters, partial words, and multi-line drags).
    Falls back to a horizontally-locked strip when dragging over non-text / scanned areas.
    """
    sx, sy = start_pt
    ex, ey = end_pt

    if chars:
        # Only snap to text if at least one endpoint is near text or drag box intersects text
        def has_near_char(px: float, py: float, tol_x: float = 14.0, tol_y: float = 12.0) -> bool:
            for x0, y0, x1, y1, _c, _b, _l in chars:
                if (x0 - tol_x) <= px <= (x1 + tol_x) and (y0 - tol_y) <= py <= (y1 + tol_y):
                    return True
            return False

        near = has_near_char(sx, sy) or has_near_char(ex, ey)
        if not near:
            rx0, rx1 = min(sx, ex), max(sx, ex)
            ry0, ry1 = min(sy, ey), max(sy, ey)
            for x0, y0, x1, y1, _c, _b, _l in chars:
                cx = (x0 + x1) * 0.5
                cy = (y0 + y1) * 0.5
                if rx0 <= cx <= rx1 and ry0 <= cy <= ry1:
                    near = True
                    break

        if near:
            raw_quads, _text = compute_char_text_selection(chars, start_pt, end_pt)
            if raw_quads:
                padded = []
                for x0, y0, x1, y1 in raw_quads:
                    pad_y = max(0.8, (y1 - y0) * 0.06)
                    padded.append((x0, y0 - pad_y, x1, y1 + pad_y))
                return (padded, True)

    # Scanned / non-text fallback: horizontally-locked smooth highlight bar
    half_h = max(6.0, float(fallback_thickness_pt) * 0.65)
    x0, x1 = min(sx, ex), max(sx, ex)
    if x1 - x0 < 4.0:
        x1 = x0 + 4.0
    return ([(x0, sy - half_h, x1, sy + half_h)], False)
