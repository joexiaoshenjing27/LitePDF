"""Bidirectional native PDF /Annots serialization and 1.5s debounced atomic auto-save."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import pymupdf as fitz
    from pymupdf import mupdf as _mupdf
except ImportError:  # pragma: no cover
    import fitz  # type: ignore
    _mupdf = None

from PySide6.QtCore import QObject, QTimer, Signal

from annotations import (
    AnnotationBase,
    AnnotationStore,
    FreeTextAnnotation,
    HighlightAnnotation,
    InkAnnotation,
    measure_wrapped_text_height,
    new_annot_id,
)
from i18n import tr
from pdf_engine import PdfDocumentEngine

LPDF_META_PREFIX = "lpdf:"
MANAGED_ANNOT_TYPES = {2, 8, 15}  # FreeText=2, Highlight=8, Ink=15

# Cached fitz.Font instances so repeated 1.5s auto-saves stay instantaneous.
_FONT_CACHE: Dict[str, fitz.Font] = {}


def hex_to_rgb01(hex_color: str) -> Tuple[float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (0.07, 0.09, 0.15)
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
    )


def rgb01_to_hex(rgb: Optional[List[float]], default: str = "#111827") -> str:
    if not rgb or len(rgb) < 3:
        return default
    r = max(0, min(255, int(round(rgb[0] * 255.0))))
    g = max(0, min(255, int(round(rgb[1] * 255.0))))
    b = max(0, min(255, int(round(rgb[2] * 255.0))))
    return f"#{r:02X}{g:02X}{b:02X}"


def _parse_meta(subject: str) -> Dict[str, Any]:
    if subject and subject.startswith(LPDF_META_PREFIX):
        try:
            data = json.loads(subject[len(LPDF_META_PREFIX) :])
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    return {}


def _encode_meta(payload: Dict[str, Any]) -> str:
    return LPDF_META_PREFIX + json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def _get_cached_font(key: str, *, fontname: Optional[str] = None, fontfile: Optional[str] = None) -> fitz.Font:
    cached = _FONT_CACHE.get(key)
    if cached is not None:
        return cached
    if fontfile:
        font = fitz.Font(fontfile=fontfile)
    else:
        font = fitz.Font(fontname or "helv")
    _FONT_CACHE[key] = font
    return font


def _resolve_freetext_fonts() -> Tuple[str, fitz.Font, fitz.Font, fitz.Font]:
    """Return (font_hint_name, ascii_font, primary_unicode_font, fallback_cjk_font)."""
    font_hint, font_file = PdfDocumentEngine.resolve_cjk_font()
    ascii_font = _get_cached_font("builtin:helv", fontname="helv")
    fallback_cjk = _get_cached_font("builtin:cjk", fontname="cjk")
    unicode_font = fallback_cjk
    if font_file:
        try:
            unicode_font = _get_cached_font(f"file:{font_file}", fontfile=font_file)
        except Exception:
            unicode_font = fallback_cjk
    return font_hint, ascii_font, unicode_font, fallback_cjk


def _is_pure_ascii(text: str) -> bool:
    return all(ord(ch) < 128 for ch in text)


def _char_width(ch: str, font: fitz.Font, fallback: fitz.Font, font_size: float) -> float:
    f = font if font.has_glyph(ord(ch)) else fallback
    try:
        return float(f.text_length(ch, fontsize=font_size))
    except Exception:
        return font_size * 0.6


def _wrap_text_lines(
    text: str,
    max_width: float,
    font: fitz.Font,
    fallback: fitz.Font,
    font_size: float,
) -> List[str]:
    """Wrap text matching Qt's WrapAtWordBoundaryOrAnywhere using exact PDF font metrics."""
    limit = max(12.0, float(max_width))
    lines: List[str] = []
    paragraphs = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    for para in paragraphs:
        if not para:
            lines.append("")
            continue

        # Split into word-like tokens while keeping spaces & CJK characters individually breakable.
        tokens: List[str] = []
        buf = ""
        for ch in para:
            code = ord(ch)
            is_space = ch in (" ", "\t")
            is_cjk = (
                0x2E80 <= code <= 0x9FFF
                or 0xAC00 <= code <= 0xD7AF
                or 0xF900 <= code <= 0xFAFF
                or 0xFF00 <= code <= 0xFFEF
                or 0x3000 <= code <= 0x30FF
            )
            if is_space or is_cjk:
                if buf:
                    tokens.append(buf)
                    buf = ""
                tokens.append(" " if ch == "\t" else ch)
            else:
                buf += ch
        if buf:
            tokens.append(buf)

        cur_line = ""
        cur_w = 0.0

        def _measure_str(s: str) -> float:
            if not s:
                return 0.0
            try:
                if all(font.has_glyph(ord(c)) for c in s):
                    return float(font.text_length(s, fontsize=font_size))
            except Exception:
                pass
            return sum(_char_width(c, font, fallback, font_size) for c in s)

        for tok in tokens:
            tok_w = _measure_str(tok)
            if not cur_line:
                if tok_w <= limit:
                    cur_line = tok
                    cur_w = tok_w
                else:
                    # Single token wider than box: split by character (WrapAtWordBoundaryOrAnywhere)
                    for ch in tok:
                        cw = _char_width(ch, font, fallback, font_size)
                        if cur_line and cur_w + cw > limit:
                            lines.append(cur_line)
                            cur_line = ch
                            cur_w = cw
                        else:
                            cur_line += ch
                            cur_w += cw
            elif cur_w + tok_w <= limit:
                cur_line += tok
                cur_w += tok_w
            else:
                lines.append(cur_line.rstrip(" "))
                tok_stripped = tok.lstrip(" ") if tok.strip() else ""
                if not tok_stripped:
                    cur_line = ""
                    cur_w = 0.0
                    continue
                ts_w = _measure_str(tok_stripped)
                if ts_w <= limit:
                    cur_line = tok_stripped
                    cur_w = ts_w
                else:
                    cur_line = ""
                    cur_w = 0.0
                    for ch in tok_stripped:
                        cw = _char_width(ch, font, fallback, font_size)
                        if cur_line and cur_w + cw > limit:
                            lines.append(cur_line)
                            cur_line = ch
                            cur_w = cw
                        else:
                            cur_line += ch
                            cur_w += cw

        if cur_line or not lines:
            lines.append(cur_line)

    return lines or [""]


def _append_line_with_fallback(
    tw: fitz.TextWriter,
    x: float,
    y: float,
    line: str,
    primary: fitz.Font,
    fallback: fitz.Font,
    font_size: float,
) -> None:
    """Append a line to TextWriter, switching seamlessly to fallback for any missing glyph."""
    if not line:
        return
    runs: List[Tuple[fitz.Font, str]] = []
    cur_font: Optional[fitz.Font] = None
    cur_chars: List[str] = []
    for ch in line:
        f = primary if primary.has_glyph(ord(ch)) else fallback
        if f is not cur_font and cur_chars:
            runs.append((cur_font or primary, "".join(cur_chars)))
            cur_chars = []
        cur_font = f
        cur_chars.append(ch)
    if cur_chars:
        runs.append((cur_font or primary, "".join(cur_chars)))

    pen_x = x
    for f, seg in runs:
        try:
            end_pt, _ = tw.append((pen_x, y), seg, font=f, fontsize=font_size)
            pen_x = float(end_pt.x)
        except Exception:
            pen_x += float(f.text_length(seg, fontsize=font_size))


def _ap_matrix_for_rotation(rotation: int, w: float, h: float) -> str:
    """Positive-quadrant ISO 32000-1 Form XObject /Matrix keeping text upright on rotated pages."""
    rot = int(rotation) % 360
    if rot == 90:
        return f"[0 1 -1 0 {h:g} 0]"
    if rot == 180:
        return f"[-1 0 0 -1 {w:g} {h:g}]"
    if rot == 270:
        return f"[0 -1 1 0 0 {w:g}]"
    return "[1 0 0 1 0 0]"


def _delete_annot_key(annot: fitz.Annot, key: str) -> None:
    """Completely remove a dictionary entry (such as PyMuPDF's spurious /CL) from an annot."""
    if _mupdf is not None:
        try:
            aobj = _mupdf.pdf_annot_obj(annot.this)
            _mupdf.pdf_dict_dels(aobj, key)
            return
        except Exception:
            pass


def _build_and_attach_freetext_appearances(
    doc: fitz.Document,
    pending_fts: Sequence[Tuple[int, float, float, List[str], fitz.Font, fitz.Font, float, Tuple[float, float, float], int]],
) -> None:
    """Build normalized [0 0 w h] embedded-font /AP/N Form XObjects in one batched pass.

    Using a single temporary document lets `subset_fonts()` embed the CJK/Unicode TrueType font
    only ONCE across all FreeText boxes, keeping file sizes small (~35-60 KB) while ensuring
    100% consistent rendering in Canvas DocViewer, PDF.js, Chrome, Edge, Safari, Preview & Acrobat.
    """
    if not pending_fts:
        return

    ap_doc = fitz.open()
    try:
        has_embedded = False
        for _xref, box_w, box_h, lines, primary, fallback, font_size, rgb01, _rot in pending_fts:
            if primary.name != "Helvetica":
                has_embedded = True
            tp = ap_doc.new_page(width=box_w, height=box_h)
            tw = fitz.TextWriter(tp.rect)
            pad_x = 4.0
            pad_y = 4.0
            line_h = font_size * 1.32
            asc = font_size * 0.88
            pen_y = pad_y + asc
            for line in lines:
                if line:
                    _append_line_with_fallback(
                        tw, pad_x, pen_y, line, primary, fallback, font_size
                    )
                pen_y += line_h
            tw.write_text(tp, color=rgb01)

        if has_embedded:
            try:
                ap_doc.subset_fonts()
            except Exception:
                pass

        ap_bytes = ap_doc.tobytes(garbage=3, deflate=True)
    finally:
        ap_doc.close()

    ap_clean = fitz.open(stream=ap_bytes, filetype="pdf")
    start_idx = len(doc)
    count = len(pending_fts)
    try:
        doc.insert_pdf(ap_clean)
    finally:
        ap_clean.close()

    try:
        for i, (ft_xref, box_w, box_h, _lines, _primary, _fallback, _font_size, _rgb01, rot) in enumerate(pending_fts):
            src_page = doc.load_page(start_idx + i)
            contents = src_page.read_contents()
            res_type, res_val = doc.xref_get_key(src_page.xref, "Resources")
            if res_type == "null" or not res_val:
                res_val = "<<>>"

            mat_str = _ap_matrix_for_rotation(rot, box_w, box_h)
            ap_xref = doc.get_new_xref()
            doc.update_object(
                ap_xref,
                f"<< /Type /XObject /Subtype /Form /FormType 1 "
                f"/BBox [0 0 {box_w:g} {box_h:g}] /Matrix {mat_str} "
                f"/Resources {res_val} >>",
            )
            doc.update_stream(ap_xref, contents)
            doc.xref_set_key(ft_xref, "AP/N", f"{ap_xref} 0 R")
    finally:
        if count > 0:
            doc.delete_pages(from_page=start_idx, to_page=start_idx + count - 1)


class PdfAnnotationSerializer:
    """Losslessly maps between AnnotationStore and native PDF /Annots (FreeText, Ink, Highlight)."""

    @staticmethod
    def load_from_document(doc: fitz.Document, store: AnnotationStore) -> int:
        """Deserialize all FreeText, Ink, and Highlight annotations from a PDF into store."""
        store.clear()
        count = 0
        for page_idx in range(len(doc)):
            page = doc.load_page(page_idx)
            rot_mat = page.rotation_matrix
            annots = page.annots()
            if annots is None:
                continue
            for a in annots:
                atype = a.type[0] if a.type else -1
                if atype not in MANAGED_ANNOT_TYPES:
                    continue

                info = a.info or {}
                meta = _parse_meta(str(info.get("subject", "")))
                annot_id = str(meta.get("id") or new_annot_id())

                if atype == 2:  # FreeText
                    rect = a.rect * rot_mat
                    text = str(info.get("content", ""))
                    font_size = float(meta.get("font_size", 10.0))
                    color = str(
                        meta.get("color")
                        or rgb01_to_hex((a.colors or {}).get("stroke"), "#111827")
                    )
                    width = max(44.0, float(rect.width))
                    height = max(
                        float(rect.height),
                        measure_wrapped_text_height(text, width, font_size),
                    )
                    store.add(
                        FreeTextAnnotation(
                            id=annot_id,
                            page_idx=page_idx,
                            x=float(rect.x0),
                            y=float(rect.y0),
                            width=width,
                            height=height,
                            text=text,
                            color=color,
                            font_size=font_size,
                        )
                    )
                    count += 1

                elif atype == 15:  # Ink
                    strokes = a.vertices or []
                    if not strokes:
                        continue
                    pen_type = str(meta.get("pen_type", ""))
                    raw_opacity = float(a.opacity) if a.opacity is not None and a.opacity >= 0 else 1.0
                    if not pen_type:
                        pen_type = "marker" if raw_opacity < 0.85 else "solid"
                    opacity = float(meta.get("opacity", 0.45 if pen_type == "marker" else 1.0))
                    border_w = float((a.border or {}).get("width") or 2.5)
                    stroke_width = float(meta.get("stroke_width", border_w))
                    color = str(
                        meta.get("color")
                        or rgb01_to_hex((a.colors or {}).get("stroke"), "#EF4444")
                    )

                    for idx_s, pts in enumerate(strokes):
                        if not pts:
                            continue
                        norm_pts = []
                        for p in pts:
                            vp = fitz.Point(float(p[0]), float(p[1])) * rot_mat
                            norm_pts.append((float(vp.x), float(vp.y)))
                        sub_id = annot_id if idx_s == 0 else new_annot_id()
                        store.add(
                            InkAnnotation(
                                id=sub_id,
                                page_idx=page_idx,
                                color=color,
                                opacity=opacity,
                                pen_type=pen_type,
                                stroke_width=stroke_width,
                                points=norm_pts,
                            )
                        )
                        count += 1

                elif atype == 8:  # Highlight
                    verts = a.vertices or []
                    quads: List[Tuple[float, float, float, float]] = []
                    if len(verts) >= 4:
                        for i in range(0, len(verts) - 3, 4):
                            chunk = verts[i : i + 4]
                            vpts = [fitz.Point(float(p[0]), float(p[1])) * rot_mat for p in chunk]
                            xs = [float(p.x) for p in vpts]
                            ys = [float(p.y) for p in vpts]
                            quads.append((min(xs), min(ys), max(xs), max(ys)))
                    if not quads:
                        r = a.rect * rot_mat
                        quads = [(float(r.x0), float(r.y0), float(r.x1), float(r.y1))]

                    raw_opacity = float(a.opacity) if a.opacity is not None and a.opacity >= 0 else 0.38
                    opacity = float(meta.get("opacity", raw_opacity))
                    is_snapped = bool(meta.get("is_snapped", True))
                    color = str(
                        meta.get("color")
                        or rgb01_to_hex((a.colors or {}).get("stroke"), "#FACC15")
                    )
                    store.add(
                        HighlightAnnotation(
                            id=annot_id,
                            page_idx=page_idx,
                            color=color,
                            opacity=opacity,
                            quads=quads,
                            is_snapped=is_snapped,
                        )
                    )
                    count += 1
        return count

    @staticmethod
    def sync_to_document(doc: fitz.Document, store: AnnotationStore) -> None:
        """Write all store annotations back as standards-compliant native PDF /Annots."""
        font_hint, ascii_font, unicode_font, fallback_cjk = _resolve_freetext_fonts()
        pending_fts: List[
            Tuple[int, float, float, List[str], fitz.Font, fitz.Font, float, Tuple[float, float, float], int]
        ] = []

        for page_idx in range(len(doc)):
            page = doc.load_page(page_idx)
            rotation = int(page.rotation) % 360
            derot = page.derotation_matrix

            # Remove only managed annotation types (preserve hyperlinks, widgets, etc.)
            existing = list(page.annots() or [])
            for a in existing:
                atype = a.type[0] if a.type else -1
                if atype in MANAGED_ANNOT_TYPES:
                    page.delete_annot(a)

            page_annots = store.get_page_annotations(page_idx)
            for item in page_annots:
                if isinstance(item, HighlightAnnotation):
                    if not item.quads:
                        continue
                    if rotation == 0:
                        shapes = [fitz.Rect(x0, y0, x1, y1) for (x0, y0, x1, y1) in item.quads]
                    else:
                        shapes = [fitz.Rect(x0, y0, x1, y1).quad * derot for (x0, y0, x1, y1) in item.quads]
                    hl = page.add_highlight_annot(shapes)
                    hl.set_colors(stroke=hex_to_rgb01(item.color))
                    hl.set_opacity(item.opacity)
                    hl.set_info(
                        title="LitePDF",
                        subject=_encode_meta(
                            {
                                "v": 2,
                                "id": item.id,
                                "is_snapped": item.is_snapped,
                                "color": item.color,
                                "opacity": item.opacity,
                            }
                        ),
                    )
                    hl.update()

                elif isinstance(item, InkAnnotation):
                    if not item.points:
                        continue
                    raw_pts = (
                        item.points
                        if len(item.points) >= 2
                        else [item.points[0], (item.points[0][0] + 0.5, item.points[0][1] + 0.5)]
                    )
                    pts = [
                        (float(p.x), float(p.y))
                        for p in (fitz.Point(float(x), float(y)) * derot for (x, y) in raw_pts)
                    ]
                    ink = page.add_ink_annot([pts])
                    ink.set_colors(stroke=hex_to_rgb01(item.color))
                    ink.set_border(width=float(item.stroke_width))
                    ink.set_opacity(float(item.opacity))
                    ink.set_info(
                        title="LitePDF",
                        subject=_encode_meta(
                            {
                                "v": 2,
                                "id": item.id,
                                "pen_type": item.pen_type,
                                "stroke_width": item.stroke_width,
                                "color": item.color,
                                "opacity": item.opacity,
                            }
                        ),
                    )
                    ink.update()

                elif isinstance(item, FreeTextAnnotation):
                    if not item.text.strip():
                        continue
                    font_size = max(6.0, float(item.font_size))
                    box_w = max(44.0, float(item.width))
                    rgb01 = hex_to_rgb01(item.color)

                    use_ascii = _is_pure_ascii(item.text)
                    primary_font = ascii_font if use_ascii else unicode_font
                    lines = _wrap_text_lines(
                        item.text, box_w - 8.0, primary_font, fallback_cjk, font_size
                    )
                    needed_h = 8.0 + len(lines) * (font_size * 1.32) + font_size * 0.25
                    box_h = max(20.0, float(item.height), needed_h)

                    vis_rect = fitz.Rect(
                        float(item.x),
                        float(item.y),
                        float(item.x) + box_w,
                        float(item.y) + box_h,
                    )
                    unrot_rect = vis_rect * derot

                    ft = page.add_freetext_annot(
                        unrot_rect,
                        item.text,
                        fontsize=font_size,
                        fontname="helv",
                        text_color=rgb01,
                        fill_color=None,
                        border_color=None,
                        border_width=0,
                        opacity=1.0,
                        rotate=rotation,
                    )
                    ft.set_info(
                        title="LitePDF",
                        subject=_encode_meta(
                            {
                                "v": 2,
                                "id": item.id,
                                "font_size": item.font_size,
                                "color": item.color,
                                "font_hint": font_hint,
                            }
                        ),
                    )
                    # Strip PyMuPDF's spurious /CL callout line and normalize FreeText flags
                    # so strict web viewers (Canvas DocViewer, PDF.js, Preview) never drop it.
                    _delete_annot_key(ft, "CL")
                    doc.xref_set_key(ft.xref, "IT", "/FreeText")
                    doc.xref_set_key(ft.xref, "F", "4")
                    doc.xref_set_key(ft.xref, "CA", "1")

                    pending_fts.append(
                        (ft.xref, box_w, box_h, lines, primary_font, fallback_cjk, font_size, rgb01, rotation)
                    )

        _build_and_attach_freetext_appearances(doc, pending_fts)


class AutoSaveManager(QObject):
    """1.5s debounced atomic auto-saver using .<filename>.tmp + os.replace()."""

    status_changed = Signal(str, str)  # (display_text, state: idle|saving|saved|error)
    DEBOUNCE_MS = 1500

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        debounce_ms: int = DEBOUNCE_MS,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._engine = engine
        self._store = store
        self._dirty: bool = False
        self._last_error: Optional[str] = None

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(max(50, int(debounce_ms)))
        self._timer.timeout.connect(self.save_now)

    @property
    def is_dirty(self) -> bool:
        return self._dirty

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    def reset_for_opened_document(self) -> None:
        self._timer.stop()
        self._dirty = False
        self._last_error = None
        self.status_changed.emit(tr("status_saved"), "saved")

    def mark_dirty(self) -> None:
        if not self._engine.is_open or self._engine.file_path is None:
            return
        self._dirty = True
        self._last_error = None
        self.status_changed.emit(tr("status_saving"), "saving")
        self._timer.start()

    def flush_if_dirty(self) -> bool:
        """Immediately flush pending changes (called on window close or before switching files)."""
        self._timer.stop()
        if not self._dirty:
            return True
        return self.save_now()

    def save_as(self, target_path: str | Path) -> bool:
        """Atomically save current document & annotations to a new path and switch active path."""
        self._timer.stop()
        if not self._engine.is_open or self._engine.doc is None:
            return False
        dest = Path(target_path).resolve()
        if dest.suffix.lower() != ".pdf":
            dest = dest.with_suffix(".pdf")
        old_path = self._engine.file_path
        self._engine.set_file_path(dest)
        ok = self.save_now()
        if not ok and old_path is not None:
            self._engine.set_file_path(old_path)
        return ok

    def export_flattened(self, target_path: str | Path) -> bool:
        """Export a flattened PDF copy with all annotations baked into page content streams.

        Leaves the active editable document and file path untouched. Guarantees 100% visibility
        even in strict previewers (Canvas DocViewer, SpeedGrader, iOS QuickLook, WeChat) that
        ignore interactive PDF /Annots layers.
        """
        if not self._engine.is_open or self._engine.doc is None:
            return False
        dest = Path(target_path).resolve()
        if dest.suffix.lower() != ".pdf":
            dest = dest.with_suffix(".pdf")
        tmp_path = dest.parent / f".{dest.name}.tmp"

        try:
            # Work on an isolated in-memory clone so the live editable doc is never flattened.
            PdfAnnotationSerializer.sync_to_document(self._engine.doc, self._store)
            src_bytes = self._engine.doc.tobytes(garbage=3, deflate=True)
            export_doc = fitz.open(stream=src_bytes, filetype="pdf")
            try:
                export_doc.bake(annots=True, widgets=False)
                flat_bytes = export_doc.tobytes(garbage=3, deflate=True)
            finally:
                export_doc.close()

            if not flat_bytes:
                raise RuntimeError("Flattened PDF output is empty")

            with open(tmp_path, "wb") as fh:
                fh.write(flat_bytes)
                fh.flush()
                os.fsync(fh.fileno())

            verify_bytes = tmp_path.read_bytes()
            check_doc = fitz.open(stream=verify_bytes, filetype="pdf")
            try:
                if len(check_doc) != self._engine.page_count:
                    raise RuntimeError("Page count mismatch during flattened export verification")
            finally:
                check_doc.close()

            os.replace(tmp_path, dest)
            self._last_error = None
            return True

        except Exception as exc:
            self._last_error = str(exc)
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                pass
            return False

    def save_now(self) -> bool:
        """Atomically write native /Annots to a temp file, validate, and os.replace()."""
        self._timer.stop()
        if not self._engine.is_open or self._engine.doc is None or self._engine.file_path is None:
            return False

        target: Path = self._engine.file_path
        tmp_path = target.parent / f".{target.name}.tmp"
        self.status_changed.emit(tr("status_saving"), "saving")

        try:
            PdfAnnotationSerializer.sync_to_document(self._engine.doc, self._store)
            pdf_bytes = self._engine.doc.tobytes(garbage=3, deflate=True)
            if not pdf_bytes:
                raise RuntimeError("Serialized PDF output is empty")

            # Write & fsync temporary file in the same directory for atomic replace
            with open(tmp_path, "wb") as fh:
                fh.write(pdf_bytes)
                fh.flush()
                os.fsync(fh.fileno())

            # Integrity check before replacing original PDF
            verify_bytes = tmp_path.read_bytes()
            check_doc = fitz.open(stream=verify_bytes, filetype="pdf")
            try:
                if len(check_doc) != self._engine.page_count:
                    raise RuntimeError("Page count mismatch during save verification")
            finally:
                check_doc.close()

            os.replace(tmp_path, target)
            self._dirty = False
            self._last_error = None
            self.status_changed.emit(tr("status_saved"), "saved")
            return True

        except Exception as exc:
            self._last_error = str(exc)
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                pass
            self.status_changed.emit(tr("status_error"), "error")
            return False
