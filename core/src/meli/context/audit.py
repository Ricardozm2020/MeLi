import hashlib
import sqlite3
import threading
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from meli.storage.crypto import Cipher

GENESIS = "0" * 64


class AuditEntry(BaseModel):
    """A record of context that left (or was held back from) the core."""

    at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    recipient: str
    task: str
    shared: list[str]  # ContextItem ids
    withheld: list[str]
    pending_approval: list[str]

    def digest(self, prev_hash: str) -> str:
        """Hash of this entry chained to the previous one."""
        return hashlib.sha256((prev_hash + self.model_dump_json()).encode()).hexdigest()


class AuditLog:
    """Append-only, hash-chained log of every context disclosure (in memory)."""

    def __init__(self) -> None:
        self._entries: list[tuple[AuditEntry, str]] = []

    def _last_hash(self) -> str:
        return self._entries[-1][1] if self._entries else GENESIS

    def record(self, entry: AuditEntry) -> None:
        self._entries.append((entry, entry.digest(self._last_hash())))

    def entries(self, recipient: str | None = None) -> list[AuditEntry]:
        return [e for e, _ in self._entries if recipient is None or e.recipient == recipient]

    def verify(self) -> bool:
        prev = GENESIS
        for entry, stored in self._entries:
            if entry.digest(prev) != stored:
                return False
            prev = stored
        return True


class SqliteAuditLog(AuditLog):
    """Persistent audit log.

    Each row stores the encrypted entry and a SHA-256 hash chained to the
    previous row, so deleting or editing a past disclosure breaks ``verify()``.
    The recipient stays in clear so the log can be filtered without
    decrypting everything; the task text and item ids are encrypted.
    """

    def __init__(self, conn: sqlite3.Connection, cipher: Cipher) -> None:
        self._conn = conn
        self._cipher = cipher
        self._lock = threading.Lock()

    def _last_hash(self) -> str:
        row = self._conn.execute("SELECT hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        return row[0] if row else GENESIS

    def record(self, entry: AuditEntry) -> None:
        with self._lock, self._conn:
            prev = self._last_hash()
            self._conn.execute(
                "INSERT INTO audit (at, recipient, body, prev_hash, hash) VALUES (?, ?, ?, ?, ?)",
                (
                    entry.at.isoformat(),
                    entry.recipient,
                    self._cipher.encrypt(entry.model_dump_json(), prev),
                    prev,
                    entry.digest(prev),
                ),
            )

    def _rows(self, recipient: str | None = None) -> list[tuple]:
        sql = "SELECT body, prev_hash, hash FROM audit"
        args: tuple = ()
        if recipient is not None:
            sql += " WHERE recipient = ?"
            args = (recipient,)
        return self._conn.execute(sql + " ORDER BY seq", args).fetchall()

    def entries(self, recipient: str | None = None) -> list[AuditEntry]:
        return [
            AuditEntry.model_validate_json(self._cipher.decrypt(body, prev))
            for body, prev, _ in self._rows(recipient)
        ]

    def verify(self) -> bool:
        expected_prev = GENESIS
        for body, prev, stored in self._rows():
            if prev != expected_prev:
                return False
            try:
                entry = AuditEntry.model_validate_json(self._cipher.decrypt(body, prev))
            except Exception:
                return False
            if entry.digest(prev) != stored:
                return False
            expected_prev = stored
        return True
