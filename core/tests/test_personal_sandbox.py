import ast
import sys
from pathlib import Path

import pytest

from meli.context import ContextBroker
from meli.personal import sandbox
from meli.personal.decisions import draft
from meli.personal.domain import Goal, Observation
from meli.personal.repository import Repository
from meli.personal.service import NewTask, Service

PASS = {
    "test_math.py": """import unittest
class Math(unittest.TestCase):
    def test_sum(self):
        self.assertEqual(1 + 1, 2)
"""
}
mac = pytest.mark.skipif(sys.platform != "darwin", reason="real sandbox runs on macOS CI")


def new_task(root):
    service = Service(Repository(root))
    task = service.create(NewTask(goal=Goal(title="salary"), objective="sum", acceptance="two"))
    return service, task.id


def verify(service, key, files):
    version = service.attach(key, files)
    run = service.propose(key, "verify")
    assert run.proposal.content == {
        "revision": version,
        "snapshot": ", ".join(sorted(files)),
        "command": sandbox.COMMAND,
    }
    service.decide(key, run.id, "approve")
    return service.store.read().tasks[key]


@mac
def test_versioned_success_failure_and_expiration(tmp_path):
    service, key = new_task(tmp_path)
    task = verify(service, key, PASS)
    run = task.runs[-1]
    assert run.artifact.exit_code == 0 and run.artifact.version == task.revision
    assert "test_sum" in run.artifact.output and "macOS" in run.artifact.environment
    assert task.verified().source == run.id and task.revision in draft(task)
    assert [e.event for e in service.store.history() if e.run == run.id] == [
        "preview",
        "approve",
        "started",
        "returned",
        "verified",
    ]
    failed = verify(service, key, {"test_math.py": PASS["test_math.py"].replace(", 2", ", 9")})
    assert failed.revision != task.revision and failed.verified() is None
    assert "AssertionError" in failed.runs[-1].artifact.output
    assert failed.runs[-1].artifact.outcome == "failed" and draft(failed) is None
    assert verify(service, key, {"empty.py": "pass"}).runs[-1].artifact.exit_code == 3


@mac
def test_isolation_and_interrupted_receipt(tmp_path, monkeypatch):
    monkeypatch.setenv("MELI_TEST_SENTINEL", "owner-only")
    service, key = new_task(tmp_path)
    files = {
        "test_limits.py": f"""import os, socket, unittest
class Limits(unittest.TestCase):
    def test_scope(self):
        self.assertNotIn("MELI_TEST_SENTINEL",os.environ)
        with self.assertRaises(PermissionError):
            open({str(tmp_path / "personal.key")!r}, "rb")
        with self.assertRaises(PermissionError):
            open("test_limits.py","w")
        with self.assertRaises(PermissionError):
            open({str(tmp_path / "outside")!r},"w")
        with self.assertRaises(PermissionError):
            socket.socket().bind(("127.0.0.1",0))
        with open(os.environ["TMPDIR"]+"/allowed","w") as f:
            f.write("ok")
"""
    }
    check = verify(service, key, files).runs[-1].artifact
    assert check.outcome == "passed", check.output
    original = sandbox.isolated
    monkeypatch.setattr(
        sandbox, "isolated", lambda files, script, timeout: original(files, script, 0.3)
    )
    task = verify(service, key, {"test_sleep.py": "import time; time.sleep(30)"})
    result = task.runs[-1].artifact
    assert result.outcome == "interrupted" and result.exit_code == -1
    assert result.output == "time limit exceeded" and task.verified() is None


def test_no_host_fallback(tmp_path, monkeypatch):
    service, key = new_task(tmp_path)
    with pytest.raises(ValueError, match="Select"):
        service.propose(key, "verify")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sandbox.subprocess, "run", lambda *a, **kw: pytest.fail("host fallback"))
    task = verify(service, key, PASS)
    assert task.runs[-1].artifact.outcome == "unavailable"
    assert task.verified() is None and "sandbox-exec" in task.runs[-1].artifact.output


def test_snapshot_scope_and_changes_require_new_decision(tmp_path):
    service, key = new_task(tmp_path)
    for bad in ({"../test.py": "pass"}, {"a.py": "", "A.py": ""}, {}):
        with pytest.raises(ValueError):
            service.attach(key, bad)
    service.attach(key, {"test_x.py": 'password="abcdefghi"'})
    with pytest.raises(ValueError, match="sensitive"):
        service.propose(key, "verify")
    service.attach(key, PASS)
    run = service.propose(key, "verify")
    with pytest.raises(ValueError, match="snapshot"):
        service.decide(key, run.id, "partial", ("snapshot",))
    service.observe(key, Observation(source="owner", key="B", at=20, kind="revision", value="B"))
    task = service.store.read().tasks[key]
    assert not task.snapshot and task.runs[-1].status == "expired"
    assert not any(e.event == "started" for e in service.store.history())


def test_broker_checks_payload_again_before_dispatch(tmp_path, monkeypatch):
    service, key = new_task(tmp_path)
    run = service.propose(key, "review")
    with pytest.raises(ValueError, match="unapproved"):
        ContextBroker.delivery({"private": "owner"})
    monkeypatch.setattr(ContextBroker, "delivery", staticmethod(lambda content: {}))
    service.decide(key, run.id, "approve")
    task = service.store.read().tasks[key]
    assert task.runs[-1].status == "expired" and not task.evidence
    assert service.store.history()[-1].event == "expired"


def test_only_service_dispatches_and_only_isolation_spawns_python():
    root = Path(sandbox.__file__).parent
    calls = set()
    for path in root.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "execute" and path.name != "repository.py":
                    calls.add(path.name)
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess":
                    assert path.name in {"sandbox.py", "decisions.py"}
                    if path.name == "decisions.py":
                        assert ast.literal_eval(node.args[0].elts[0]) == "git"
    assert calls == {"service.py"}


@mac
def test_assistants_compare_real_patch_without_changing_snapshot(tmp_path):
    service = Service(Repository(tmp_path))
    task = service.create(
        NewTask(
            goal=Goal(title="interview"),
            objective="function",
            acceptance="None is missing",
            prior="old-judgment",
            private="owner-only",
        )
    )
    key = task.id
    files = {
        "app.py": "def missing(x, memo=[]):\n    return x == None\n",
        "test_app.py": """import unittest
from app import missing
class App(unittest.TestCase):
    def test_missing(self):
        self.assertTrue(missing(None))
        self.assertFalse(missing(0))
""",
    }
    version = service.attach(key, files)
    first = service.propose(key, "implement")
    assert first.proposal.content["prior"] == "old-judgment"
    service.decide(key, first.id, "partial", ("prior",))
    current = service.store.read().tasks[key]
    assert current.next_step() == "verify"
    patch = current.runs[-1].artifact
    assert patch.outcome == "analyzed", patch.output
    assert "+    return x is None" in patch.output and current.verified() is None
    replaced = service.propose(key, "implement")
    second = service.propose(key, "review")
    with pytest.raises(ValueError, match="pending"):
        service.decide(key, replaced.id, "approve")
    assert "old-judgment" not in second.model_dump_json()
    assert "owner-only" not in second.model_dump_json()
    assert second.proposal.recipient != first.proposal.recipient
    service.decide(key, second.id, "approve")
    current = service.store.read().tasks[key]
    assert current.id == key and current.revision == version and current.snapshot == files
    assert current.runs[-2].status == "expired"
    result = current.comparison()
    assert result.extra == ["app.py:1: mutable default"]
    assert result.repeated == ["app.py:2: None comparison"]
    assert result.elapsed_ms > 0 and result.cost_usd == 0 and result.tests == "unverified"
    assert result.question and current.next_step() == "resolve"
    checked = verify(service, key, files)
    assert checked.verified() and checked.comparison().tests == "passed"
    assert draft(checked) is None and checked.next_step() == "resolve"
    with pytest.raises(ValueError, match="pending"):
        service.resolve(key, "wrong")
    service.resolve(key, result.question)
    assert version in draft(service.store.read().tasks[key])
    assert len([e for e in service.store.history() if e.event == "started"]) == 3


@mac
def test_review_suggested_after_repeated_failures_only(tmp_path):
    service, key = new_task(tmp_path)
    bad = {
        "test_f.py": "import unittest\nclass X(unittest.TestCase):\n def test_x(self): self.fail()"
    }
    assert verify(service, key, bad).next_step() == "verify"
    task = verify(service, key, bad)
    assert task.next_step() == "review"
    assert [r.proposal.purpose for r in task.runs] == ["verify", "verify"]
    assert verify(service, key, PASS).next_step() == "draft"


def test_corrections_are_scoped_editable_and_never_grant_access(tmp_path):
    from meli.personal.decisions import agenda

    service, key = new_task(tmp_path)
    request = NewTask(goal=Goal(title="salary"), objective="other", acceptance="ok")
    same = service.create(request)
    different = service.create(request.model_copy(update={"goal": Goal(title="work")}))

    def row(item):
        return next(x for x in agenda(service.store.read(), 1, 30) if x.task_id == item)

    with pytest.raises(ValueError, match="candidate"):
        service.correct(key, "automatic", True)
    note = service.correct(key, "one time", review_first=True)
    assert row(key).step == "review" and row(same.id).step == "verify"
    assert row(key).correction == note and not row(same.id).advice
    edited = service.correct(key, "repeat me", True, review_first=True)
    assert row(same.id).step == "review" and row(different.id).step == "verify"
    assert edited.id == note.id and edited.source == key
    assert row(same.id).advice == ["repeat me"] and not row(different.id).advice
    run = service.propose(same.id, "review")
    assert run.status == "pending" and "repeat me" not in run.model_dump_json()
    service.correct(key, "local change")
    assert not row(same.id).advice and not any(
        e.event == "started" for e in service.store.history()
    )
