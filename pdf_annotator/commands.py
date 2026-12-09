"""Global Undo / Redo command stack for annotation edits."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, List, Optional

from annotations import AnnotationBase, AnnotationStore, rotate_annotation_90
from pdf_engine import PdfDocumentEngine


class Command(ABC):
    """Atomic undoable/redoable edit command."""

    @abstractmethod
    def execute(self) -> None:
        ...

    @abstractmethod
    def undo(self) -> None:
        ...


class AddAnnotationCommand(Command):
    def __init__(self, store: AnnotationStore, annot: AnnotationBase) -> None:
        self._store = store
        self._annot = annot.clone()

    def execute(self) -> None:
        self._store.add(self._annot.clone())

    def undo(self) -> None:
        self._store.remove(self._annot.id)


class RemoveAnnotationCommand(Command):
    def __init__(self, store: AnnotationStore, annot: AnnotationBase) -> None:
        self._store = store
        self._annot = annot.clone()

    def execute(self) -> None:
        self._store.remove(self._annot.id)

    def undo(self) -> None:
        self._store.add(self._annot.clone())


class BatchRemoveAnnotationsCommand(Command):
    """Bundles all annotations erased during one eraser swipe into a single Undo step."""

    def __init__(self, store: AnnotationStore, annots: List[AnnotationBase]) -> None:
        self._store = store
        self._annots = [a.clone() for a in annots]

    def execute(self) -> None:
        for a in self._annots:
            self._store.remove(a.id)

    def undo(self) -> None:
        for a in self._annots:
            self._store.add(a.clone())


class ModifyAnnotationCommand(Command):
    def __init__(
        self,
        store: AnnotationStore,
        before: AnnotationBase,
        after: AnnotationBase,
    ) -> None:
        self._store = store
        self._before = before.clone()
        self._after = after.clone()

    def execute(self) -> None:
        self._store.replace(self._after.clone())

    def undo(self) -> None:
        self._store.replace(self._before.clone())


class MovePageCommand(Command):
    """Undoable page reordering that keeps PDF pages and AnnotationStore indices synchronized."""

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        from_idx: int,
        to_final_idx: int,
        on_structure_changed: Callable[[int], None],
    ) -> None:
        self._engine = engine
        self._store = store
        self._from_idx = int(from_idx)
        self._to_final_idx = int(to_final_idx)
        self._on_changed = on_structure_changed

    def execute(self) -> None:
        self._engine.move_page(self._from_idx, self._to_final_idx)
        self._store.move_page(self._from_idx, self._to_final_idx)
        self._on_changed(self._to_final_idx)

    def undo(self) -> None:
        self._engine.move_page(self._to_final_idx, self._from_idx)
        self._store.move_page(self._to_final_idx, self._from_idx)
        self._on_changed(self._from_idx)


class RotatePageCommand(Command):
    """Undoable 90-degree page rotation that transforms 72 DPI annotations in lockstep."""

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        page_idx: int,
        delta_deg: int,
        on_structure_changed: Callable[[int], None],
    ) -> None:
        self._engine = engine
        self._store = store
        self._page_idx = int(page_idx)
        self._delta_deg = 90 if (delta_deg % 360) == 90 else -90
        self._on_changed = on_structure_changed
        self._before_annots: Optional[List[AnnotationBase]] = None

    def execute(self) -> None:
        if self._before_annots is None:
            self._before_annots = [
                a.clone() for a in self._store.get_page_annotations(self._page_idx)
            ]
        old_w, old_h = self._engine.rotate_page(self._page_idx, self._delta_deg)
        rotated = [
            rotate_annotation_90(a, old_w, old_h, self._delta_deg)
            for a in self._before_annots
        ]
        self._store.replace_page_annotations(self._page_idx, rotated)
        self._on_changed(self._page_idx)

    def undo(self) -> None:
        self._engine.rotate_page(self._page_idx, -self._delta_deg)
        if self._before_annots is not None:
            self._store.replace_page_annotations(self._page_idx, self._before_annots)
        self._on_changed(self._page_idx)


class DeletePageCommand(Command):
    """Undoable page deletion preserving both single-page PDF bytes and page annotations."""

    def __init__(
        self,
        engine: PdfDocumentEngine,
        store: AnnotationStore,
        page_idx: int,
        on_structure_changed: Callable[[int], None],
    ) -> None:
        self._engine = engine
        self._store = store
        self._page_idx = int(page_idx)
        self._on_changed = on_structure_changed
        self._page_bytes: Optional[bytes] = None
        self._removed_annots: List[AnnotationBase] = []

    def execute(self) -> None:
        self._page_bytes = self._engine.delete_page(self._page_idx)
        self._removed_annots = self._store.remove_page(self._page_idx)
        focus_idx = max(0, min(self._page_idx, self._engine.page_count - 1))
        self._on_changed(focus_idx)

    def undo(self) -> None:
        if self._page_bytes is None:
            return
        self._engine.insert_page_bytes(self._page_idx, self._page_bytes)
        self._store.insert_page(self._page_idx, self._removed_annots)
        self._on_changed(self._page_idx)


class UndoManager:
    """Lightweight command history supporting Ctrl+Z / Ctrl+Y and change notifications."""

    def __init__(self, max_depth: int = 200) -> None:
        self._max_depth = max_depth
        self._undo_stack: List[Command] = []
        self._redo_stack: List[Command] = []
        self._listeners: List[Callable[[], None]] = []

    def add_listener(self, callback: Callable[[], None]) -> None:
        self._listeners.append(callback)

    def _notify(self) -> None:
        for cb in self._listeners:
            cb()

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def clear(self) -> None:
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._notify()

    def push_and_execute(self, cmd: Command, already_executed: bool = False) -> None:
        if not already_executed:
            cmd.execute()
        self._undo_stack.append(cmd)
        if len(self._undo_stack) > self._max_depth:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self._notify()

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)
        self._notify()
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        cmd = self._redo_stack.pop()
        cmd.execute()
        self._undo_stack.append(cmd)
        self._notify()
        return True
