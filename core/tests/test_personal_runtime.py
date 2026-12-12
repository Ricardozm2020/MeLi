import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

from meli.personal.domain import Goal, Observation
from meli.personal.repository import Repository
from meli.personal.service import NewTask, Service


class Recorder:
    name = "reviewer"

    def __init__(self):
        self.calls = []

    def execute(self, proposal):
        self.calls.append(proposal)
        return "unverified"


def setup_task(root):
    service = Service(Repository(root), Recorder(), clock=lambda: 10)
    task = service.create(
        NewTask(
            goal=Goal(title="meet"),
            objective="test",
            acceptance="pass",
            prior="sensitive-example",
            private="do-not-share",
            revision="A",
        )
    )
    run = service.propose(task.id, "implement")
    return service, task.id, run.id


def cli(root, *args):
    return json.loads(
        subprocess.check_output(
            [sys.executable, "-m", "meli.personal", "--root", str(root), *args], text=True
        )
    )


def test_cli_durable_across_processes(tmp_path):
    item = cli(tmp_path, "create", "interview", "prepare", "two stories")
    key = item["id"]
    assert cli(tmp_path, "list")["tasks"][key] == item
    assert cli(tmp_path, "pause", key)["state"] == "paused"
    assert cli(tmp_path, "resume", key)["state"] == "active"
    run = cli(tmp_path, "propose", key, "review")["runs"][0]
    result = cli(tmp_path, "decide", key, run["id"], "approve")["runs"][0]
    assert result["id"] == run["id"] and result["receipt"].startswith("simulation:")
    assert cli(tmp_path, "cancel", key)["state"] == "withdrawn"
    assert cli(tmp_path, "show", key)["state"] == "withdrawn"


def test_encrypted_snapshot_and_audit_are_atomic(tmp_path):
    service, key, run = setup_task(tmp_path)
    assert [e.event for e in service.store.history()] == ["created", "preview"]
    assert service.executor.calls == []
    with pytest.raises(RuntimeError, match="abort"):
        with service.store.transaction() as (desk, entries):
            desk.tasks.clear()
            entries.append(service.store.history()[0])
            raise RuntimeError("abort")
    assert key in service.store.read().tasks and len(service.store.history()) == 2
    service.decide(key, run, "partial", ("prior",))
    assert service.executor.calls[0].content == {
        "objective": "test",
        "acceptance": "pass",
        "revision": "A",
    }
    assert [e.event for e in service.store.history()] == [
        "created",
        "preview",
        "partial",
        "started",
        "returned",
    ]
    db = service.store.path
    with sqlite3.connect(db) as conn:
        for name, columns in (("workspace", ["id", "body"]), ("journal", ["seq", "body"])):
            assert [r[1] for r in conn.execute(f"PRAGMA table_info({name})")] == columns
        conn.execute("UPDATE journal SET body=(SELECT body FROM journal WHERE seq=1) WHERE seq=2")
    with pytest.raises(InvalidTag):
        service.store.history()
    for marker in (b"sensitive-example", b"do-not-share", b"reviewer", run.encode()):
        assert marker not in db.read_bytes()
    assert (tmp_path / "personal.key").stat().st_mode & 0o077 == 0


def interrupt(root: Path, task_id, run_id, point):
    # Exit immediately on either side of the durable dispatch boundary.
    script = """
import os,sys
from pathlib import Path
from meli.personal.repository import Repository
from meli.personal.service import Service
class Tool:
    name="reviewer"
    def execute(self,proposal):
        os._exit(42)
class Interrupted(Service):
    def advance(self):
        if sys.argv[4]=="approved":
            os._exit(41)
        super().advance()
Interrupted(Repository(Path(sys.argv[1])),Tool()).decide(sys.argv[2],sys.argv[3],"approve")
"""
    proc = subprocess.run([sys.executable, "-c", script, str(root), task_id, run_id, point])
    assert proc.returncode == (41 if point == "approved" else 42)


@pytest.mark.parametrize("change", ["none", "recipient", "revision", "withdraw", "started"])
def test_recovery_at_dispatch_boundary(tmp_path, change):
    _, key, run = setup_task(tmp_path)
    interrupt(tmp_path, key, run, "started" if change == "started" else "approved")
    tool = Recorder()
    service = Service(Repository(tmp_path), tool)
    if change == "recipient":
        tool.name = "another"
    if change == "revision":
        service.observe(
            key, Observation(source="git", key="new", at=12, kind="revision", value="B")
        )
    if change == "withdraw":
        service.state(key, "withdrawn")
    service.restart()
    service.restart()
    stored = service.store.read().tasks[key].runs
    assert len(stored) == 1 and stored[0].id == run
    assert (
        stored[0].status
        == {
            "none": "returned",
            "recipient": "expired",
            "revision": "expired",
            "withdraw": "cancelled",
            "started": "unknown",
        }[change]
    )
    assert len(tool.calls) == int(change == "none")
    events = [e.event for e in service.store.history() if e.run == run]
    assert events.count("approve") == 1 and events.count("returned") == int(change == "none")
    assert events.count("started") == int(change in ("none", "started"))


def test_omitted_revision_never_leaves_in_envelope(tmp_path):
    service, key, run = setup_task(tmp_path)
    service.decide(key, run, "partial", ("revision",))
    [actual] = service.executor.calls
    assert "revision" not in actual.content and actual.revision == ""
    assert service.store.read().tasks[key].evidence[0].revision == "A"


def test_denial_and_pause_never_dispatch(tmp_path):
    service, key, run = setup_task(tmp_path)
    service.state(key, "paused")
    with pytest.raises(ValueError, match="pending"):
        service.decide(key, run, "approve")
    service.state(key, "active")
    service.decide(key, run, "deny")
    service.restart()
    assert service.executor.calls == []
    assert service.store.read().tasks[key].runs[0].status == "denied"


@pytest.mark.parametrize("change", ["priority", "title"])
def test_recovery_rechecks_goal_without_losing_priority_only_edits(tmp_path, change):
    service, key, run = setup_task(tmp_path)
    interrupt(tmp_path, key, run, "approved")
    service.revise_goal(
        key, Goal(title="meet" if change == "priority" else "new purpose", priority=9)
    )
    service.restart()
    stored = service.store.read().tasks[key].runs[0]
    assert stored.id == run and stored.status == ("expired" if change == "title" else "returned")
    assert len(service.executor.calls) == int(change == "priority")
    if change == "title":
        expired = [e for e in service.store.history() if e.run == run and e.event == "expired"]
        assert len(expired) == 1 and expired[0].detail == "goal changed"


@pytest.mark.parametrize("withdraw", [False, True])
def test_result_after_owner_decision_retains_trace_and_never_reopens(tmp_path, withdraw):
    service, key, run = setup_task(tmp_path)

    class Delayed(Recorder):
        def execute(self, proposal):
            assert service.store.history()[-1].event == "started"
            if withdraw:
                Service(Repository(tmp_path)).state(key, "withdrawn")
            return super().execute(proposal)

    service.executor = Delayed()
    service.decide(key, run, "approve")
    service.restart()
    task = service.store.read().tasks[key]
    assert len(service.executor.calls) == 1
    assert task.runs[0].receipt == "unverified" and task.evidence[0].source == run
    assert task.next_step() == ("withdrawn" if withdraw else "verify")
    assert bool(task.materials("review")) != withdraw
    assert service.store.history()[-1].event == "returned"
