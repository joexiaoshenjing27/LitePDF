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

        # Dedicated lightweight thumbnail LRU cache (isolated from high-res main canvas cache)
        self._max_thumb_entries: int = 240
        self._max_thumb_memory_bytes: int = 36 * 1024 * 1024
        self._thumb_cache: OrderedDict[Tuple[int, int, float], RenderCacheEntry] = OrderedDict()
        self._current_thumb_memory_bytes: int = 0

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
        self.clear_thumbnail_cache()
        self._words_cache.clear()
        self._chars_cache.clear()
        self._page_sizes.clear()
        self._file_path = None
        if self._doc is not None:
            try:
                self._doc.close()
            finally:
                self._doc = None

    def _refresh_page_sizes(self) -> None:
        if self._doc is None:
            self._page_sizes = []
        else:
            self._page_sizes = [
                (float(page.rect.width), float(page.rect.height)) for page in self._doc
            ]

    def _clear_all_caches(self) -> None:
        self.clear_cache()
        self.clear_thumbnail_cache()
        self._words_cache.clear()
        self._chars_cache.clear()

    # ------------------------------------------------------------------
    # In-memory structural page mutations (Reorder / Rotate / Delete / Insert)
    # ------------------------------------------------------------------
    def move_page(self, from_idx: int, to_final_idx: int) -> None:
        """Move page from_idx so it lands at to_final_idx (both 0-based)."""
        if self._doc is None:
            return
        n = self.page_count
        if not (0 <= from_idx < n and 0 <= to_final_idx < n) or from_idx == to_final_idx:
            return
        if to_final_idx > from_idx:
            to_arg = to_final_idx + 1 if to_final_idx + 1 < n else -1
        else:
            to_arg = to_final_idx
        self._doc.move_page(from_idx, to_arg)
        self._refresh_page_sizes()
        self._clear_all_caches()

    def rotate_page(self, page_idx: int, delta_deg: int) -> Tuple[float, float]:
        """Rotate page_idx by delta_deg (+90 or -90) and return previous (width_pt, height_pt)."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            raise IndexError(f"Page index out of range: {page_idx}")
        old_w, old_h = self._page_sizes[page_idx]
        page = self._doc.load_page(page_idx)
        page.set_rotation((int(page.rotation) + int(delta_deg)) % 360)
        reloaded = self._doc.load_page(page_idx)
        self._page_sizes[page_idx] = (float(reloaded.rect.width), float(reloaded.rect.height))
        self.invalidate_page(page_idx)
        self.invalidate_thumbnail(page_idx)
        self._words_cache.pop(page_idx, None)
        self._chars_cache.pop(page_idx, None)
        return (old_w, old_h)

    def export_single_page_bytes(self, page_idx: int) -> bytes:
        """Serialize a single page into standalone PDF bytes (for lossless DeletePage undo)."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            raise IndexError(f"Page index out of range: {page_idx}")
        single = fitz.open()
        try:
            single.insert_pdf(self._doc, from_page=page_idx, to_page=page_idx)
            return single.tobytes()
        finally:
            single.close()

    def delete_page(self, page_idx: int) -> bytes:
        """Delete page_idx (preserving >= 1 page) and return its serialized PDF bytes."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            raise IndexError(f"Page index out of range: {page_idx}")
        if self.page_count <= 1:
            raise ValueError("Cannot delete the last remaining page")
        saved_bytes = self.export_single_page_bytes(page_idx)
        self._doc.delete_page(page_idx)
        self._refresh_page_sizes()
        self._clear_all_caches()
        return saved_bytes

    def insert_page_bytes(self, page_idx: int, page_bytes: bytes) -> None:
        """Insert single-page PDF bytes at page_idx (used to undo page deletion)."""
        if self._doc is None:
            return
        idx = max(0, min(page_idx, self.page_count))
        src = fitz.open(stream=page_bytes, filetype="pdf")
        try:
            self._doc.insert_pdf(src, start_at=idx)
        finally:
            src.close()
        self._refresh_page_sizes()
        self._clear_all_caches()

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
    # Dedicated Lightweight Thumbnail LRU Cache
    # ------------------------------------------------------------------
    def clear_thumbnail_cache(self) -> None:
        self._thumb_cache.clear()
        self._current_thumb_memory_bytes = 0

    def invalidate_thumbnail(self, page_idx: int) -> None:
        keys = [k for k in self._thumb_cache if k[0] == page_idx]
        for k in keys:
            entry = self._thumb_cache.pop(k)
            self._current_thumb_memory_bytes = max(
                0, self._current_thumb_memory_bytes - entry.byte_size
            )

    def get_cached_thumbnail(
        self, page_idx: int, max_px: int = 168, dpr: float = 1.0
    ) -> Optional[QImage]:
        key = (page_idx, int(max_px), round(max(1.0, float(dpr)), 2))
        entry = self._thumb_cache.get(key)
        if entry is not None:
            self._thumb_cache.move_to_end(key)
            return entry.image
        return None

    def render_thumbnail(
        self, page_idx: int, max_px: int = 168, dpr: float = 1.0
    ) -> Optional[QImage]:
        """Render a crisp low-memory thumbnail (annots=False so live vector annotations paint cleanly)."""
        if self._doc is None or not (0 <= page_idx < self.page_count):
            return None
        dpr_norm = round(max(1.0, float(dpr)), 2)
        max_px_int = max(48, int(max_px))
        key = (page_idx, max_px_int, dpr_norm)
        existing = self._thumb_cache.get(key)
        if existing is not None:
            self._thumb_cache.move_to_end(key)
            return existing.image

        w_pt, h_pt = self._page_sizes[page_idx]
        longest = max(1.0, float(w_pt), float(h_pt))
        scale = (float(max_px_int) * dpr_norm) / longest
        page = self._doc.load_page(page_idx)
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False, annots=False)

        qimg = QImage(
            pix.samples,
            pix.width,
            pix.height,
            pix.stride,
            QImage.Format.Format_RGB888,
        ).copy()
        qimg.setDevicePixelRatio(dpr_norm)

        byte_size = int(qimg.sizeInBytes())
        entry = RenderCacheEntry(image=qimg, scale_key=round(scale, 4), byte_size=byte_size)
        self._thumb_cache[key] = entry
        self._thumb_cache.move_to_end(key)
        self._current_thumb_memory_bytes += byte_size

        while len(self._thumb_cache) > 1 and (
            len(self._thumb_cache) > self._max_thumb_entries
            or self._current_thumb_memory_bytes > self._max_thumb_memory_bytes
        ):
            oldest_key, oldest_entry = self._thumb_cache.popitem(last=False)
            if oldest_key == key:
                self._thumb_cache[oldest_key] = oldest_entry
                break
            self._current_thumb_memory_bytes = max(
                0, self._current_thumb_memory_bytes - oldest_entry.byte_size
            )
        return qimg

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
            ("msyh", Path(r"C:\Windows\Fonts\msyh.ttc")),
            ("msyh", Path(r"C:\Windows\Fonts\msyh.ttf")),
            ("simsun", Path(r"C:\Windows\Fonts\simsun.ttc")),
        ]
        mac_candidates = [
            ("pingfang", Path("/System/Library/Fonts/PingFang.ttc")),
            ("stheiti", Path("/System/Library/Fonts/STHeiti Medium.ttc")),
            ("hiragino", Path("/System/Library/Fonts/Hiragino Sans GB.ttc")),
        ]
        for font_name, font_path in win_candidates + mac_candidates:
            if font_path.is_file():
                return (font_name, str(font_path))
        return ("china-s", None)
