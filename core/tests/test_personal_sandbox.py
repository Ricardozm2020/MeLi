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
