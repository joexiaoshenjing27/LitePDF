"""PDF document engine: memory-stream loading, LRU HiDPI render cache, and text word extraction."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz  # type: ignore

from PySide6.QtGui import QImage


@dataclass(frozen=True)
class RenderCacheEntry:
    image: QImage
    scale_key: float
    byte_size: int


class PdfDocumentEngine:
    """Manages an in-memory PyMuPDF document with LRU bitmap caching.

    Opening a PDF reads all bytes into memory immediately and closes the OS file
    descriptor, avoiding Windows file locks (PermissionError) during auto-save.
    """

    def __init__(
        self,
        max_cached_pages: int = 12,
        max_memory_bytes: int = 150 * 1024 * 1024,
    ) -> None:
        self._doc: Optional[fitz.Document] = None
        self._file_path: Optional[Path] = None
        self._page_sizes: List[Tuple[float, float]] = []

        # LRU cache: key = (page_idx, scale_key), value = RenderCacheEntry
        self._max_cached_pages = max(4, max_cached_pages)
        self._max_memory_bytes = max(32 * 1024 * 1024, max_memory_bytes)
        self._render_cache: OrderedDict[Tuple[int, float], RenderCacheEntry] = OrderedDict()
        self._current_memory_bytes: int = 0

        # Fallback index: page_idx -> most recently rendered entry (for smooth zoom preview)
        self._latest_page_image: Dict[int, RenderCacheEntry] = {}

        # Per-page cached word boxes & character boxes (72 DPI PDF coordinates)
        self._words_cache: Dict[int, List[Tuple]] = {}
        self._chars_cache: Dict[int, List[Tuple[float, float, float, float, str, int, int]]] = {}

    # ------------------------------------------------------------------
    # Document lifecycle
    # ------------------------------------------------------------------
    @property
    def is_open(self) -> bool:
        return self._doc is not None

    @property
    def file_path(self) -> Optional[Path]:
        return self._file_path

    def set_file_path(self, path: str | Path) -> None:
        self._file_path = Path(path).resolve()

    @property
    def doc(self) -> Optional[fitz.Document]:
        return self._doc

    @property
    def page_count(self) -> int:
        return len(self._page_sizes)

    @property
    def page_sizes(self) -> List[Tuple[float, float]]:
        """List of (width_pt, height_pt) in 72 DPI PDF logical coordinates."""
        return self._page_sizes

    def open_file(self, path: str | Path) -> None:
        """Load a PDF file completely into memory so the file handle is never held open."""
        target = Path(path).resolve()
        raw_bytes = target.read_bytes()
        self.open_bytes(raw_bytes, file_path=target)

    def open_bytes(self, data: bytes, file_path: Optional[Path] = None) -> None:
        """Load a PDF from an in-memory byte stream."""
        new_doc = fitz.open(stream=data, filetype="pdf")
        self.close()
        self._doc = new_doc
        self._file_path = file_path
        self._page_sizes = [
            (float(page.rect.width), float(page.rect.height)) for page in self._doc
        ]

    def close(self) -> None:
        """Close the current document and release all cached bitmaps."""
        self.clear_cache()
        self._words_cache.clear()
        self._chars_cache.clear()
        self._page_sizes.clear()
        self._file_path = None
        if self._doc is not None:
            try:
                self._doc.close()
            finally:
                self._doc = None

    # ------------------------------------------------------------------
    # LRU Render Cache
    # ------------------------------------------------------------------
    @staticmethod
    def _make_scale_key(zoom: float, dpr: float) -> float:
        return round(float(zoom) * float(dpr), 3)

    @property
    def cache_stats(self) -> Dict[str, int]:
        return {
            "entries": len(self._render_cache),
            "memory_bytes": self._current_memory_bytes,
            "max_entries": self._max_cached_pages,
            "max_memory_bytes": self._max_memory_bytes,
        }

    def clear_cache(self) -> None:
        self._render_cache.clear()
        self._latest_page_image.clear()
        self._current_memory_bytes = 0

    def invalidate_page(self, page_idx: int) -> None:
        keys = [k for k in self._render_cache if k[0] == page_idx]
        for k in keys:
            entry = self._render_cache.pop(k)
            self._current_memory_bytes -= entry.byte_size
        self._latest_page_image.pop(page_idx, None)

    def get_cached_image(self, page_idx: int, zoom: float, dpr: float) -> Optional[QImage]:
        """Return exact-resolution cached QImage if available, refreshing LRU order."""
        key = (page_idx, self._make_scale_key(zoom, dpr))
        entry = self._render_cache.get(key)
        if entry is not None:
            self._render_cache.move_to_end(key)
            return entry.image
        return None

    def get_preview_image(self, page_idx: int) -> Optional[QImage]:
        """Return the most recently rendered QImage for a page (for lag-free zoom preview)."""
        entry = self._latest_page_image.get(page_idx)
        return entry.image if entry is not None else None

    def render_page(self, page_idx: int, zoom: float, dpr: float = 1.0) -> Optional[QImage]:
        """Render a base page (annots=False so vector annotations render cleanly without ghosting)."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            return None

        dpr = max(1.0, float(dpr))
        scale_key = self._make_scale_key(zoom, dpr)
        cache_key = (page_idx, scale_key)

        existing = self._render_cache.get(cache_key)
        if existing is not None:
            self._render_cache.move_to_end(cache_key)
            return existing.image

        page = self._doc.load_page(page_idx)
        matrix = fitz.Matrix(scale_key, scale_key)
        # Exclude /Annots from base raster because managed annotations are drawn live by QPainter
        pix = page.get_pixmap(matrix=matrix, alpha=False, annots=False)

        qimg = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        ).copy()
        qimg.setDevicePixelRatio(dpr)

        byte_size = int(qimg.sizeInBytes())
        entry = RenderCacheEntry(image=qimg, scale_key=scale_key, byte_size=byte_size)

        self._render_cache[cache_key] = entry
        self._render_cache.move_to_end(cache_key)
        self._current_memory_bytes += byte_size
        self._latest_page_image[page_idx] = entry

        self._evict_if_needed(keep_key=cache_key)
        return qimg

    def _evict_if_needed(self, keep_key: Tuple[int, float]) -> None:
        while len(self._render_cache) > 1 and (
            len(self._render_cache) > self._max_cached_pages
            or self._current_memory_bytes > self._max_memory_bytes
        ):
            oldest_key, oldest_entry = self._render_cache.popitem(last=False)
            if oldest_key == keep_key:
                self._render_cache[oldest_key] = oldest_entry
                break
            self._current_memory_bytes = max(
                0, self._current_memory_bytes - oldest_entry.byte_size
            )
            if self._latest_page_image.get(oldest_key[0]) is oldest_entry:
                self._latest_page_image.pop(oldest_key[0], None)

    # ------------------------------------------------------------------
    # Text word boxes & CJK font helper
    # ------------------------------------------------------------------
    def get_page_words(self, page_idx: int) -> List[Tuple]:
        """Return cached page.get_text('words') in 72 DPI PDF logical coordinates."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            return []
        if page_idx not in self._words_cache:
            page = self._doc.load_page(page_idx)
            self._words_cache[page_idx] = page.get_text("words")
        return self._words_cache[page_idx]

    def get_page_chars(self, page_idx: int) -> List[Tuple[float, float, float, float, str, int, int]]:
        """Return cached per-character boxes (x0, y0, x1, y1, ch, block_no, line_no)."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            return []
        if page_idx not in self._chars_cache:
            page = self._doc.load_page(page_idx)
            raw = page.get_text("rawdict")
            chars: List[Tuple[float, float, float, float, str, int, int]] = []
            for b_idx, block in enumerate(raw.get("blocks", [])):
                if block.get("type") != 0:
                    continue
                for l_idx, line in enumerate(block.get("lines", [])):
                    for span in line.get("spans", []):
                        for ch in span.get("chars", []):
                            bbox = ch.get("bbox")
                            c = ch.get("c", "")
                            if bbox and c:
                                chars.append(
                                    (float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]), str(c), b_idx, l_idx)
                                )
            self._chars_cache[page_idx] = chars
        return self._chars_cache[page_idx]

    @staticmethod
    def resolve_cjk_font() -> Tuple[str, Optional[str]]:
        """Return (font_name, font_file_or_None) for CJK text rendering/writing."""
        win_candidates = [
            Path(r"C:\Windows\Fonts\msyh.ttc"),
            Path(r"C:\Windows\Fonts\msyh.ttf"),
            Path(r"C:\Windows\Fonts\simsun.ttc"),
        ]
        for font_path in win_candidates:
            if font_path.is_file():
                return ("msyh", str(font_path))
        return ("china-s", None)
