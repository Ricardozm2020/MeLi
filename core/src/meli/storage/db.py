import sqlite3
from pathlib import Path

# Ordered migrations. Never edit an applied one; append a new one instead.
MIGRATIONS: list[str] = [
    """
    CREATE TABLE memories (
        id TEXT PRIMARY KEY,
        content BLOB NOT NULL,
        sensitivity INTEGER NOT NULL,
        evidence BLOB NOT NULL,
        tags BLOB NOT NULL,
        updated_at TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE audit (
        seq INTEGER PRIMARY KEY,
        at TEXT NOT NULL,
        recipient TEXT NOT NULL,
        body BLOB NOT NULL,
        prev_hash TEXT NOT NULL,
        hash TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE approvals (
        id TEXT PRIMARY KEY,
        created_at TEXT NOT NULL,
        status TEXT NOT NULL,
        body BLOB NOT NULL
    );
    """,
]


def connect(path: Path | str) -> sqlite3.Connection:
    """Open the database and apply pending migrations."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for i, sql in enumerate(MIGRATIONS[version:], start=version + 1):
        with conn:
            conn.executescript(sql)
            conn.execute(f"PRAGMA user_version = {i}")
    return conn
