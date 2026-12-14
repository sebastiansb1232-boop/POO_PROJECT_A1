from __future__ import annotations

import threading
from dataclasses import replace

from .base import REPOSITORIES, Repository
from .records import SessionRecord


@REPOSITORIES.register("memory")
class InMemoryRepository(Repository[SessionRecord]):
    """Guarda en una lista; se pierde al apagar el servidor. Ideal para pruebas."""

    def __init__(self) -> None:
        self._items: dict[int, SessionRecord] = {}
        self._next_id = 1
        self._lock = threading.Lock()

    def add(self, item: SessionRecord) -> SessionRecord:
        with self._lock:
            saved = replace(item, id=self._next_id)
            self._items[saved.id] = saved
            self._next_id += 1
            return saved

    def get(self, item_id: int) -> SessionRecord | None:
        return self._items.get(item_id)

    def list(self, limit: int = 50) -> list[SessionRecord]:
        return sorted(self._items.values(), key=lambda r: r.id, reverse=True)[:limit]

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    def __len__(self) -> int:
        return len(self._items)
