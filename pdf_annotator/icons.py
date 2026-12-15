"""Crisp HiDPI vector line-art icons inspired by modern Windows 11 / PDFaNote UI."""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

from theme import default_ui_font_family, get_palette


def _stroke_color() -> QColor:
    return QColor(get_palette().icon_stroke)


def _make_icon(draw_fn: Callable[[QPainter], None], size: int = 20) -> QIcon:
    """Render a vector drawing at 2x DPR onto a crisp QIcon (zero external SVG dependencies)."""
    dpr = 2.0
    px = int(size * dpr)
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    pm.setDevicePixelRatio(dpr)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    # Virtual 24x24 design grid
    scale = size / 24.0
    p.scale(scale, scale)
    draw_fn(p)
    p.end()
    return QIcon(pm)


def _pen(color: Optional[QColor] = None, width: float = 1.5) -> QPen:
    return QPen(
        color if color is not None else _stroke_color(),
        width,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )


def _draw_accent_bar(p: QPainter, hex_color: Optional[str], alpha: float = 1.0) -> None:
    if not hex_color:
        return
    c = QColor(hex_color)
    c.setAlphaF(alpha)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(QRectF(4.0, 20.0, 16.0, 2.8), 1.4, 1.4)


def icon_open() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Document with folded corner
        path = QPainterPath()
        path.moveTo(6.0, 3.5)
        path.lineTo(14.0, 3.5)
        path.lineTo(18.5, 8.0)
        path.lineTo(18.5, 20.5)
        path.lineTo(6.0, 20.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(14.0, 3.5), QPointF(14.0, 8.0))
        p.drawLine(QPointF(14.0, 8.0), QPointF(18.5, 8.0))
        # Small upward open arrow inside
        p.drawLine(QPointF(12.2, 16.5), QPointF(12.2, 11.2))
        p.drawLine(QPointF(9.8, 13.4), QPointF(12.2, 11.0))
        p.drawLine(QPointF(14.6, 13.4), QPointF(12.2, 11.0))

    return _make_icon(draw)


def icon_undo() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(8.5, 7.5)
        path.lineTo(5.0, 10.8)
        path.lineTo(8.5, 14.1)
        p.drawPath(path)

        arc = QPainterPath()
        arc.moveTo(5.5, 10.8)
        arc.lineTo(14.2, 10.8)
        arc.cubicTo(18.2, 10.8, 19.0, 14.0, 17.8, 16.5)
        arc.cubicTo(16.8, 18.4, 14.2, 18.8, 11.5, 18.8)
        p.drawPath(arc)

    return _make_icon(draw)


def icon_redo() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(15.5, 7.5)
        path.lineTo(19.0, 10.8)
        path.lineTo(15.5, 14.1)
        p.drawPath(path)

        arc = QPainterPath()
        arc.moveTo(18.5, 10.8)
        arc.lineTo(9.8, 10.8)
        arc.cubicTo(5.8, 10.8, 5.0, 14.0, 6.2, 16.5)
        arc.cubicTo(7.2, 18.4, 9.8, 18.8, 12.5, 18.8)
        p.drawPath(arc)

    return _make_icon(draw)


def icon_select(stroke_color: Optional[str] = None) -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        poly = QPolygonF([
            QPointF(6.5, 4.0),
            QPointF(6.5, 18.2),
            QPointF(10.3, 14.7),
            QPointF(13.2, 20.0),
            QPointF(15.4, 18.8),
            QPointF(12.6, 13.7),
            QPointF(17.6, 13.4),
        ])
        p.drawPolygon(poly)

    return _make_icon(draw)


def icon_text(accent_color: Optional[str] = None, stroke_color: Optional[str] = None) -> QIcon:
    """Crisp 1.5px geometric vector T glyph matching the full icon set stroke."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Top serif bar with subtle downward terminals
        p.drawLine(QPointF(5.5, 5.0), QPointF(18.5, 5.0))
        p.drawLine(QPointF(5.5, 5.0), QPointF(5.5, 7.2))
        p.drawLine(QPointF(18.5, 5.0), QPointF(18.5, 7.2))
        # Vertical stem + subtle foot
        p.drawLine(QPointF(12.0, 5.0), QPointF(12.0, 17.0))
        p.drawLine(QPointF(9.5, 17.0), QPointF(14.5, 17.0))
        _draw_accent_bar(p, accent_color or stroke_color or get_palette().icon_stroke)

    return _make_icon(draw)


def icon_status_dot(hex_color: str) -> QIcon:
    """Crisp 6px live status indicator dot on a 12px HiDPI canvas."""
    def draw(p: QPainter) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(hex_color))
        p.drawEllipse(QRectF(6.0, 6.0, 12.0, 12.0))

    return _make_icon(draw, size=12)


def icon_pen(accent_color: Optional[str] = "#EF4444", stroke_color: Optional[str] = None) -> QIcon:
    """Angled ballpoint pen outline with colored underline bar (PDFaNote style)."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Pen body & nib tilted 45 deg
        poly = QPolygonF([
            QPointF(15.2, 3.8),
            QPointF(18.8, 7.4),
            QPointF(9.6, 16.6),
            QPointF(5.4, 17.6),
            QPointF(6.4, 13.4),
        ])
        p.drawPolygon(poly)
        p.drawLine(QPointF(13.0, 6.0), QPointF(16.6, 9.6))
        _draw_accent_bar(p, accent_color)

    return _make_icon(draw)


def icon_marker(accent_color: Optional[str] = "#2563EB", stroke_color: Optional[str] = None) -> QIcon:
    """Broad chisel-tip marker outline with colored underline bar."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Thick marker body
        body = QPolygonF([
            QPointF(14.5, 3.2),
            QPointF(19.6, 8.3),
            QPointF(12.2, 15.7),
            QPointF(7.1, 10.6),
        ])
        p.drawPolygon(body)
        # Chisel tip
        tip = QPolygonF([
            QPointF(7.1, 10.6),
            QPointF(12.2, 15.7),
            QPointF(8.5, 17.4),
            QPointF(5.5, 14.4),
        ])
        p.drawPolygon(tip)
        _draw_accent_bar(p, accent_color, alpha=0.6)

    return _make_icon(draw)


def icon_highlight(accent_color: Optional[str] = "#FACC15", stroke_color: Optional[str] = None) -> QIcon:
    """Vertical/angled highlighter outline with bright highlight bar (PDFaNote style)."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Vertical highlighter barrel + slanted chisel tip
        p.drawRoundedRect(QRectF(7.5, 3.5, 9.0, 7.5), 1.5, 1.5)
        tip = QPolygonF([
            QPointF(8.8, 11.0),
            QPointF(15.2, 11.0),
            QPointF(14.0, 16.5),
            QPointF(10.0, 14.8),
        ])
        p.drawPolygon(tip)
        _draw_accent_bar(p, accent_color, alpha=0.85)

    return _make_icon(draw)


def icon_eraser(stroke_color: Optional[str] = None) -> QIcon:
    """Tilted rectangular eraser outline (PDFaNote style)."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        poly = QPolygonF([
            QPointF(13.8, 4.5),
            QPointF(19.6, 10.3),
            QPointF(11.6, 18.3),
            QPointF(7.4, 18.3),
            QPointF(4.6, 15.5),
            QPointF(4.6, 13.7),
        ])
        p.drawPolygon(poly)
        p.drawLine(QPointF(9.4, 9.0), QPointF(15.2, 14.8))
        p.drawLine(QPointF(11.6, 18.3), QPointF(18.5, 18.3))

    return _make_icon(draw)


def icon_zoom_in() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(4.5, 4.5, 11.5, 11.5))
        p.drawLine(QPointF(14.6, 14.6), QPointF(19.5, 19.5))
        p.drawLine(QPointF(10.25, 7.5), QPointF(10.25, 13.0))
        p.drawLine(QPointF(7.5, 10.25), QPointF(13.0, 10.25))

    return _make_icon(draw)


def icon_zoom_out() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(4.5, 4.5, 11.5, 11.5))
        p.drawLine(QPointF(14.6, 14.6), QPointF(19.5, 19.5))
        p.drawLine(QPointF(7.5, 10.25), QPointF(13.0, 10.25))

    return _make_icon(draw)


def icon_fit_width() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(3.5, 5.5, 17.0, 13.0), 2.0, 2.0)
        p.drawLine(QPointF(7.0, 12.0), QPointF(17.0, 12.0))
        p.drawLine(QPointF(9.2, 9.8), QPointF(7.0, 12.0))
        p.drawLine(QPointF(9.2, 14.2), QPointF(7.0, 12.0))
        p.drawLine(QPointF(14.8, 9.8), QPointF(17.0, 12.0))
        p.drawLine(QPointF(14.8, 14.2), QPointF(17.0, 12.0))

    return _make_icon(draw)


def icon_fit_page() -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        # Four clean corner brackets
        for x, y, dx, dy in [
            (4.5, 4.5, 4.5, 4.5),
            (19.5, 4.5, -4.5, 4.5),
            (4.5, 19.5, 4.5, -4.5),
            (19.5, 19.5, -4.5, -4.5),
        ]:
            p.drawLine(QPointF(x, y), QPointF(x + dx, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + dy))
        p.drawRect(QRectF(9.0, 8.0, 6.0, 8.0))

    return _make_icon(draw)


def icon_color_dot(hex_color: str) -> QIcon:
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(get_palette().swatch_border), 1.5))
        p.setBrush(QColor(hex_color))
        p.drawEllipse(QRectF(5.0, 5.0, 14.0, 14.0))

    return _make_icon(draw)


def icon_save_as() -> QIcon:
    """Floppy disk with small downward arrow (Save As, PDFaNote style)."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        path.moveTo(4.5, 4.5)
        path.lineTo(16.0, 4.5)
        path.lineTo(19.5, 8.0)
        path.lineTo(19.5, 19.5)
        path.lineTo(4.5, 19.5)
        path.closeSubpath()
        p.drawPath(path)
        # Top shutter box
        p.drawRect(QRectF(8.0, 4.5, 6.5, 4.5))
        # Down-arrow inside bottom area
        p.drawLine(QPointF(12.0, 11.5), QPointF(12.0, 16.5))
        p.drawLine(QPointF(9.8, 14.3), QPointF(12.0, 16.6))
        p.drawLine(QPointF(14.2, 14.3), QPointF(12.0, 16.6))

    return _make_icon(draw)


def icon_settings() -> QIcon:
    """Minimalist gear icon for Settings."""
    import math

    def draw(p: QPainter) -> None:
        p.setPen(_pen())
        p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy = 12.0, 12.0
        p.drawEllipse(QRectF(cx - 2.6, cy - 2.6, 5.2, 5.2))
        p.drawEllipse(QRectF(cx - 6.2, cy - 6.2, 12.4, 12.4))
        for deg in range(0, 360, 45):
            rad = math.radians(deg)
            x1 = cx + math.cos(rad) * 6.4
            y1 = cy + math.sin(rad) * 6.4
            x2 = cx + math.cos(rad) * 8.8
            y2 = cy + math.sin(rad) * 8.8
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    return _make_icon(draw)


def icon_sidebar(stroke_color: Optional[str] = None) -> QIcon:
    """Apple-HIG minimalist left-sidebar toggle icon on a 24x24 virtual grid."""
    def draw(p: QPainter) -> None:
        p.setPen(_pen(QColor(stroke_color) if stroke_color else None))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(3.5, 4.5, 17.0, 15.0), 2.5, 2.5)
        p.drawLine(QPointF(9.5, 4.5), QPointF(9.5, 19.5))
        p.drawLine(QPointF(5.7, 8.8), QPointF(7.3, 8.8))
        p.drawLine(QPointF(5.7, 12.0), QPointF(7.3, 12.0))
        p.drawLine(QPointF(5.7, 15.2), QPointF(7.3, 15.2))

    return _make_icon(draw)
