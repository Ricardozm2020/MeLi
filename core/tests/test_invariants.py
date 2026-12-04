"""Architecture invariants, checked mechanically instead of described in docs."""

import ast
import hashlib
import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from meli.app import create_app
from meli.config import Settings
from meli.storage import db

SRC = Path(__file__).resolve().parents[1] / "src" / "meli"


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def _module(path: Path) -> str:
    return ".".join(("meli", *path.relative_to(SRC).with_suffix("").parts))


def test_only_the_runtime_package_touches_nanobot():
    # Upstream nanobot changes stay behind meli.runtime, so it can be swapped.
    offenders = [
        _module(p)
        for p in SRC.rglob("*.py")
        if not _module(p).startswith("meli.runtime")
        and any(n == "nanobot" or n.startswith("nanobot.") for n in _imports(p))
    ]
    assert offenders == []


def test_policy_does_not_depend_on_relevance():
    # ContextBroker enforces policy only; choosing context is a separate step.
    assert not any("relevance" in n for n in _imports(SRC / "context" / "broker.py"))


def test_core_listens_on_localhost_by_default():
    assert Settings().host == "127.0.0.1"


def test_only_desktop_origins_may_call_the_core():
    client = TestClient(create_app(Settings(storage="memory")))

    def preflight(origin: str) -> str | None:
        r = client.options(
            "/v1/memories",
            headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
        )
        return r.headers.get("access-control-allow-origin")

    for allowed in ("http://localhost:1420", "tauri://localhost", "http://tauri.localhost"):
        assert preflight(allowed) == allowed
    assert preflight("https://evil.example") is None


# Columns allowed to hold clear text. Every other column must be an encrypted
# BLOB. Adding a clear-text column means adding it here, in review.
CLEAR_COLUMNS = {
    "memories": {"id", "sensitivity", "updated_at"},
    "audit": {"seq", "at", "recipient", "prev_hash", "hash"},
    "approvals": {"id", "created_at", "status"},
}


def test_only_allowlisted_columns_are_stored_in_clear():
    conn = db.connect(":memory:")
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    clear = {}
    for table in tables:
        cols = conn.execute(f"PRAGMA table_info({table})").fetchall()
        clear[table] = {c[1] for c in cols if c[2].upper() != "BLOB"}
    assert clear == CLEAR_COLUMNS


# Applied migrations are frozen: existing databases already ran them.
# Change the schema by appending a migration, never by editing one.
APPLIED_MIGRATIONS = [
    "834ed809",
    "ecb0d9fb",
    "b4aea260",
]


def test_applied_migrations_are_never_edited():
    digests = [hashlib.sha256(m.encode()).hexdigest()[:8] for m in db.MIGRATIONS]
    assert digests[: len(APPLIED_MIGRATIONS)] == APPLIED_MIGRATIONS


def test_desktop_api_schema_is_current():
    # The desktop client is generated from this schema; run scripts/gen-api.sh.
    schema = json.dumps(create_app(Settings(storage="memory")).openapi(), indent=2, sort_keys=True)
    checked_in = SRC.parents[2] / "apps" / "desktop" / "src" / "api" / "openapi.json"
    assert checked_in.read_text() == schema + "\n", "run scripts/gen-api.sh and commit the result"


def test_an_older_database_upgrades_to_the_latest_schema(tmp_path):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.executescript(db.MIGRATIONS[0])
    old.execute("PRAGMA user_version = 1")
    old.commit()
    old.close()
    conn = db.connect(path)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)
