"""One encrypted working set for a single owner, with a separate event journal."""

import hashlib
import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from pydantic import BaseModel

from meli.personal.domain import Desk
from meli.storage.crypto import Cipher


def home() -> Path:
    return Path.home() / ".meli-personal"


class Entry(BaseModel):
    at: int
    event: str
    task: str
    run: str = ""
    detail: str = ""


class Repository:
    def __init__(self, root: Path):
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = root / "personal.sqlite3"
        key_file = root / "personal.key"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS workspace (id INTEGER PRIMARY KEY, body BLOB)")
            db.execute("CREATE TABLE IF NOT EXISTS journal (seq INTEGER PRIMARY KEY, body BLOB)")
            if not key_file.exists() and not db.execute("SELECT 1 FROM workspace").fetchone():
                with os.fdopen(
                    os.open(key_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
                ) as f:
                    f.write(os.urandom(32))
            self.cipher = Cipher(key_file.read_bytes())

    def _load(self, db: sqlite3.Connection) -> Desk:
        row = db.execute("SELECT body FROM workspace WHERE id=1").fetchone()
        if not row:
            return Desk()
        return Desk.model_validate_json(self.cipher.decrypt(row[0], "workspace:1"))

    def read(self) -> Desk:
        with closing(sqlite3.connect(self.path)) as db:
            return self._load(db)

    @contextmanager
    def transaction(self) -> Iterator[tuple[Desk, list[Entry]]]:
        """Never run a tool inside this boundary. Persist the decision and next step together."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            desk = self._load(db)
            entries: list[Entry] = []
            yield desk, entries
            db.execute(
                "INSERT OR REPLACE INTO workspace VALUES (1,?)",
                (self.cipher.encrypt(desk.model_dump_json(), "workspace:1"),),
            )
            last = db.execute("SELECT seq,body FROM journal ORDER BY seq DESC LIMIT 1").fetchone()
            seq, previous = last if last else (0, b"")
            for entry in entries:
                seq += 1
                aad = f"journal:{seq}:{hashlib.sha256(previous).hexdigest()}"
                previous = self.cipher.encrypt(entry.model_dump_json(), aad)
                db.execute("INSERT INTO journal VALUES (?,?)", (seq, previous))

    def history(self) -> list[Entry]:
        result = []
        previous = b""
        with closing(sqlite3.connect(self.path)) as db:
            for seq, body in db.execute("SELECT seq,body FROM journal ORDER BY seq"):
                aad = f"journal:{seq}:{hashlib.sha256(previous).hexdigest()}"
                result.append(Entry.model_validate_json(self.cipher.decrypt(body, aad)))
                previous = body
        return result
