from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import replace

from gaitguard.exceptions import StorageError

from .base import REPOSITORIES, Repository
from .records import SessionRecord


@REPOSITORIES.register("sqlite")
class SqliteRepository(Repository[SessionRecord]):
    """Persistente: cada registro es una fila con su JSON. Sirve para el historial."""

    def __init__(self, path: str = ":memory:") -> None:
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        self._execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL)")

    def _execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        try:
            with self._lock, self._db:
                return self._db.execute(sql, params)
        except sqlite3.Error as exc:
            raise StorageError(str(exc)) from exc

    def add(self, item: SessionRecord) -> SessionRecord:
        payload = json.dumps(replace(item, id=None).to_dict())
        cursor = self._execute("INSERT INTO sessions (payload) VALUES (?)", (payload,))
        return replace(item, id=cursor.lastrowid)

    def get(self, item_id: int) -> SessionRecord | None:
        row = self._execute("SELECT id, payload FROM sessions WHERE id = ?", (item_id,)).fetchone()
        return self._load(row) if row else None

    def list(self, limit: int = 50) -> list[SessionRecord]:
        rows = self._execute("SELECT id, payload FROM sessions ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [self._load(row) for row in rows]

    def clear(self) -> None:
        self._execute("DELETE FROM sessions")

    def __len__(self) -> int:
        return self._execute("SELECT COUNT(*) FROM sessions").fetchone()[0]

    @staticmethod
    def _load(row: tuple) -> SessionRecord:
        record = SessionRecord.from_dict(json.loads(row[1]))
        return replace(record, id=row[0])

    def close(self) -> None:
        self._db.close()

    # --- administrador de contexto: ``with SqliteRepository(path) as repo:`` cierra solo ---
    def __enter__(self) -> "SqliteRepository":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()
