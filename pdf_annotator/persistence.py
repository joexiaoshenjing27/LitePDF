"""Bidirectional native PDF /Annots serialization and 1.5s debounced atomic auto-save."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz  # type: ignore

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


class PdfAnnotationSerializer:
    """Losslessly maps between AnnotationStore and native PDF /Annots (FreeText, Ink, Highlight)."""

    @staticmethod
    def load_from_document(doc: fitz.Document, store: AnnotationStore) -> int:
        """Deserialize all FreeText, Ink, and Highlight annotations from a PDF into store."""
        store.clear()
        count = 0
        for page_idx in range(len(doc)):
            page = doc.load_page(page_idx)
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
                    rect = a.rect
                    text = str(info.get("content", ""))
                    font_size = float(meta.get("font_size", 13.0))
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

                    # Each stroke list becomes an InkAnnotation
                    for idx_s, pts in enumerate(strokes):
                        if not pts:
                            continue
                        norm_pts = [(float(p[0]), float(p[1])) for p in pts]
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
                            xs = [float(p[0]) for p in chunk]
                            ys = [float(p[1]) for p in chunk]
                            quads.append((min(xs), min(ys), max(xs), max(ys)))
                    if not quads:
                        r = a.rect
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
        """Write all store annotations back as native PDF /Annots with standard appearance streams."""
        font_name, _font_file = PdfDocumentEngine.resolve_cjk_font()
        # PyMuPDF built-in 'china-s' guarantees clean CJK FreeText appearance streams across
        # Windows/Edge/Chrome/Adobe Acrobat without TTC subfont index failures.
        cjk_fontname = "china-s"

        for page_idx in range(len(doc)):
            page = doc.load_page(page_idx)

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
                    rects = [fitz.Rect(x0, y0, x1, y1) for (x0, y0, x1, y1) in item.quads]
                    hl = page.add_highlight_annot(rects)
                    hl.set_colors(stroke=hex_to_rgb01(item.color))
                    hl.set_opacity(item.opacity)
                    hl.set_info(
                        title="LitePDF",
                        subject=_encode_meta(
                            {
                                "v": 1,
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
                    pts = item.points if len(item.points) >= 2 else [item.points[0], (item.points[0][0] + 0.5, item.points[0][1] + 0.5)]
                    ink = page.add_ink_annot([pts])
                    ink.set_colors(stroke=hex_to_rgb01(item.color))
                    ink.set_border(width=float(item.stroke_width))
                    ink.set_opacity(float(item.opacity))
                    ink.set_info(
                        title="LitePDF",
                        subject=_encode_meta(
                            {
                                "v": 1,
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
                    rect = fitz.Rect(
                        item.x,
                        item.y,
                        item.x + max(44.0, item.width),
                        item.y + max(20.0, item.height),
                    )
                    ft = page.add_freetext_annot(
                        rect,
                        item.text,
                        fontsize=float(item.font_size),
                        fontname=cjk_fontname,
                        text_color=hex_to_rgb01(item.color),
                        fill_color=None,
                        border_color=None,
                    )
                    ft.set_info(
                        title="LitePDF",
                        subject=_encode_meta(
                            {
                                "v": 1,
                                "id": item.id,
                                "font_size": item.font_size,
                                "color": item.color,
                                "font_hint": font_name,
                            }
                        ),
                    )
                    ft.update()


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
