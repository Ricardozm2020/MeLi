import json
import sqlite3
import threading
from datetime import UTC, datetime

from meli.context.sensitivity import Sensitivity
from meli.memory.store import Memory
from meli.storage.crypto import Cipher


class SqliteMemoryStore:
    """Memories in SQLite, with content, evidence and tags encrypted per row.

    Only the id, sensitivity level and timestamp are stored in clear, so the
    database file alone reveals nothing about what MeLi remembers.
    """

    def __init__(self, conn: sqlite3.Connection, cipher: Cipher) -> None:
        self._conn = conn
        self._cipher = cipher
        self._lock = threading.Lock()

    def _row_to_memory(self, row: tuple) -> Memory:
        mid, content, sensitivity, evidence, tags, updated_at = row
        dec = self._cipher.decrypt
        return Memory(
            id=mid,
            content=dec(content, mid),
            sensitivity=Sensitivity(sensitivity),
            evidence=json.loads(dec(evidence, mid)),
            tags=set(json.loads(dec(tags, mid))),
            updated_at=datetime.fromisoformat(updated_at),
        )

    def _write(self, m: Memory) -> None:
        enc = self._cipher.encrypt
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO memories VALUES (?, ?, ?, ?, ?, ?)",
                (
                    m.id,
                    enc(m.content, m.id),
                    int(m.sensitivity),
                    enc(json.dumps(m.evidence), m.id),
                    enc(json.dumps(sorted(m.tags)), m.id),
                    m.updated_at.isoformat(),
                ),
            )

    def add(self, memory: Memory) -> Memory:
        self._write(memory)
        return memory

    def get(self, memory_id: str) -> Memory | None:
        row = self._conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return self._row_to_memory(row) if row else None

    def list(self, tag: str | None = None) -> list[Memory]:
        rows = self._conn.execute("SELECT * FROM memories ORDER BY updated_at").fetchall()
        items = [self._row_to_memory(r) for r in rows]
        return [m for m in items if tag in m.tags] if tag else items

    def update(self, memory_id: str, content: str) -> Memory:
        memory = self.get(memory_id)
        if memory is None:
            raise KeyError(memory_id)
        updated = memory.model_copy(update={"content": content, "updated_at": datetime.now(UTC)})
        self._write(updated)
        return updated

    def delete(self, memory_id: str) -> bool:
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cur.rowcount > 0
