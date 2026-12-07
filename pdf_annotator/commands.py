"""Global Undo / Redo command stack for annotation edits."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, List, Optional

from annotations import AnnotationBase, AnnotationStore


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
