import sqlite3

import pytest
from cryptography.exceptions import InvalidTag
from fastapi.testclient import TestClient

from meli.app import create_app
from meli.config import Settings
from meli.context import AuditEntry, SqliteAuditLog
from meli.memory import Memory, SqliteMemoryStore
from meli.storage import Cipher, connect, load_or_create_key


@pytest.fixture
def cipher(tmp_path):
    return Cipher(load_or_create_key(tmp_path))


def test_key_file_is_private_and_reused(tmp_path):
    key = load_or_create_key(tmp_path)
    assert (tmp_path / "data.key").stat().st_mode & 0o777 == 0o600
    assert load_or_create_key(tmp_path) == key


def test_ciphertext_is_bound_to_its_context(cipher):
    blob = cipher.encrypt("secret", "row-1")
    assert cipher.decrypt(blob, "row-1") == "secret"
    with pytest.raises(InvalidTag):
        cipher.decrypt(blob, "row-2")


def test_memory_roundtrip_and_nothing_readable_on_disk(tmp_path, cipher):
    db = tmp_path / "meli.db"
    store = SqliteMemoryStore(connect(db), cipher)
    m = store.add(Memory(content="likes hiking in Lantau", evidence=["msg:1"], tags={"hobby"}))

    reopened = SqliteMemoryStore(connect(db), cipher)
    got = reopened.get(m.id)
    assert got.content == "likes hiking in Lantau"
    assert got.evidence == ["msg:1"] and got.tags == {"hobby"}
    assert reopened.list("hobby")[0].id == m.id

    raw = db.read_bytes() + (tmp_path / "meli.db-wal").read_bytes()
    assert b"Lantau" not in raw and b"hobby" not in raw


def test_memory_update_and_delete(tmp_path, cipher):
    store = SqliteMemoryStore(connect(tmp_path / "m.db"), cipher)
    m = store.add(Memory(content="old"))
    assert store.update(m.id, "new").content == "new"
    assert store.get(m.id).content == "new"
    assert store.delete(m.id) and not store.delete(m.id)
    with pytest.raises(KeyError):
        store.update(m.id, "x")


def _entry(task):
    return AuditEntry(recipient="codex", task=task, shared=["a"], withheld=[], pending_approval=[])


def test_audit_chain_detects_tampering(tmp_path, cipher):
    db = tmp_path / "a.db"
    log = SqliteAuditLog(connect(db), cipher)
    for t in ("one", "two", "three"):
        log.record(_entry(t))
    assert [e.task for e in log.entries()] == ["one", "two", "three"]
    assert log.verify()

    conn = sqlite3.connect(db)
    with conn:
        conn.execute("DELETE FROM audit WHERE seq = 2")
    assert not SqliteAuditLog(connect(db), cipher).verify()


def test_audit_task_text_is_encrypted(tmp_path, cipher):
    db = tmp_path / "a.db"
    SqliteAuditLog(connect(db), cipher).record(_entry("quarterly salary review"))
    raw = db.read_bytes() + (tmp_path / "a.db-wal").read_bytes()
    assert b"salary" not in raw


def test_api_persists_across_restarts(settings):
    client = TestClient(create_app(settings))
    m = client.post("/v1/memories", json={"content": "prefers tea"}).json()
    client.patch(f"/v1/memories/{m['id']}", json={"content": "prefers green tea"})
    client.post("/v1/context/preview", json={"task": "t", "recipient": {"name": "codex"}})

    restarted = TestClient(create_app(settings))
    assert restarted.get(f"/v1/memories/{m['id']}").json()["content"] == "prefers green tea"
    assert restarted.get("/v1/audit/verify").json() == {"entries": 1, "intact": True}
    assert restarted.get("/v1/memories/nope").status_code == 404


def test_memory_mode_needs_no_disk(tmp_path):
    client = TestClient(create_app(Settings(data_dir=tmp_path / "x", storage="memory")))
    client.post("/v1/memories", json={"content": "c"})
    assert not (tmp_path / "x").exists()
