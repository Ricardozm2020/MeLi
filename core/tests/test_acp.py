import sys
from pathlib import Path

import pytest

from meli.context import ContextBroker, ContextItem, Recipient, Sensitivity
from meli.delegation import AcpAgent, AcpError, delegate

FAKE = [sys.executable, str(Path(__file__).with_name("fake_acp_agent.py"))]


@pytest.fixture
def workdir(tmp_path):
    (tmp_path / "notes.txt").write_text("project notes")
    return tmp_path


def agent(workdir, **kw):
    return AcpAgent(FAKE, Recipient(name="fake", trust_ceiling=Sensitivity.PERSONAL), workdir, **kw)


async def test_runs_a_task_and_enforces_boundaries(workdir):
    a = agent(workdir)
    out = await a.run("fix the bug", [ContextItem(content="uses pytest", sensitivity=1)])
    assert "fix the bug" in out and "(personal) uses pytest" in out
    assert 'PERMISSION:{"outcome": "selected", "optionId": "no"}' in out  # rejected by default
    assert "OUTSIDE:error" in out
    assert "INSIDE:project notes" in out
    assert "TERMINAL:-32601" in out
    assert (workdir / "out.txt").read_text() == "done"
    kinds = [(e.kind, e.allowed) for e in a.events]
    assert kinds == [
        ("permission", False),
        ("fs_read", False),
        ("fs_read", True),
        ("fs_write", True),
    ]


async def test_custom_permission_policy(workdir):
    out = await agent(workdir, permission_policy=lambda tool, opts: "yes").run("t", [])
    assert '"optionId": "yes"' in out


async def test_delegate_sends_only_released_context(workdir):
    items = [
        ContextItem(content="likes FastAPI", sensitivity=Sensitivity.PERSONAL),
        ContextItem(content="api_key=supersecret123", sensitivity=Sensitivity.PUBLIC),
        ContextItem(content="bank PIN 0000", sensitivity=Sensitivity.SECRET),
    ]
    result = await delegate(agent(workdir), "build an API", items, ContextBroker())
    assert "likes FastAPI" in result.output
    assert "supersecret123" not in result.output and "[REDACTED:SECRET_ASSIGNMENT]" in result.output
    assert "PIN" not in result.output


async def test_agent_that_exits_fails_cleanly(workdir):
    dead = AcpAgent([sys.executable, "-c", "pass"], Recipient(name="dead"), workdir, timeout=10)
    with pytest.raises(AcpError):
        await dead.run("t", [])


async def test_fs_errors_return_rpc_error_without_killing_read_loop(workdir):
    (workdir / "binary.bin").write_bytes(b"\x80\xff")
    (workdir / "subdir").mkdir()
    a = AcpAgent(
        [*FAKE, "--fs-errors"],
        Recipient(name="fake", trust_ceiling=Sensitivity.PERSONAL),
        workdir,
        timeout=5,
    )
    out = await a.run("check fs errors", [])
    assert "MISSING:-32002\n" in out
    assert "BINARY:-32603\n" in out
    assert "READ_DIR:-32603\n" in out
    assert "WRITE_DIR:-32603\n" in out
    assert "BAD_PARAMS:-32602\n" in out
    assert "AFTER:project notes\n" in out


async def test_unexpected_read_loop_error_fails_pending_calls_fast(workdir):
    def boom(tool, opts):
        raise RuntimeError("policy exploded")

    with pytest.raises(AcpError, match="policy exploded"):
        await agent(workdir, permission_policy=boom, timeout=10).run("t", [])


def test_run_endpoint_with_and_without_approval(tmp_path):
    from fastapi.testclient import TestClient

    from meli.app import create_app
    from meli.config import Settings

    settings = Settings(data_dir=tmp_path, agents={"fake": FAKE}, workspace_dir=tmp_path / "w")
    (tmp_path / "w").mkdir()
    (tmp_path / "w" / "notes.txt").write_text("n")
    client = TestClient(create_app(settings))
    client.post("/v1/memories", json={"content": "Backend uses FastAPI", "sensitivity": 1})
    secret = client.post(
        "/v1/memories", json={"content": "Backend budget is 50 USD", "sensitivity": 2}
    ).json()

    body = {
        "task": "backend work",
        "agent": "fake",
        "recipient": {"name": "fake", "trust_ceiling": 1},
    }
    first = client.post("/v1/delegations/run", json=body).json()
    assert first["output"] is None and first["approval"]["status"] == "pending"

    approval_id = first["approval"]["id"]
    early = client.post("/v1/delegations/run", json={**body, "approval_id": approval_id})
    assert early.status_code == 409
    client.post(f"/v1/approvals/{approval_id}/decision", json={"approve": [secret["id"]]})
    done = client.post("/v1/delegations/run", json={**body, "approval_id": approval_id}).json()
    assert "Backend budget is 50 USD" in done["output"]
    assert "Backend uses FastAPI" in done["output"]
    assert any(e["kind"] == "fs_read" and not e["allowed"] for e in done["events"])

    unknown = client.post("/v1/delegations/run", json={**body, "agent": "nope"})
    assert unknown.status_code == 400
