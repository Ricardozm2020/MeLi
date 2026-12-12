import json
import subprocess
import sys

from meli.personal.decisions import agenda, draft, git_snapshot
from meli.personal.demo import scenario
from meli.personal.domain import Goal, Observation
from meli.personal.repository import Repository
from meli.personal.service import NewTask, Service


def test_git_revision_supersedes_real_local_snapshot(tmp_path):
    repo = tmp_path / "project"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)

    def commit(at):
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "commit",
                "-q",
                "--allow-empty",
                "-m",
                str(at),
            ],
            check=True,
        )
        return git_snapshot(repo, at)

    first = commit(1)
    service = Service(Repository(tmp_path / "data"))
    task = service.create(NewTask(goal=Goal(title="fix"), objective="bug", acceptance="test"))
    assert service.observe(task.id, first)
    second = commit(2)
    assert first.value != second.value
    args = [sys.executable, "-m", "meli.personal", "--root", str(tmp_path / "data")]
    result = json.loads(subprocess.check_output([*args, "git", task.id, str(repo)]))
    assert result["revision"] == second.value
    assert not service.observe(task.id, first.model_copy(update={"key": "delayed"}))
    assert service.store.read().tasks[task.id].revision == second.value
    assert len([e for e in service.store.history() if e.event == "revision"]) == 2


def test_agenda_reasons_and_noop_when_nobody_needs_me(tmp_path):
    service = Service(Repository(tmp_path), clock=lambda: 100)

    def create(minutes):
        return service.create(
            NewTask(goal=Goal(title="demo", minutes=minutes), objective="work", acceptance="draft")
        )

    long = create(60)
    short = create(5)
    rows = agenda(service.store.read(), 100, 30)
    assert [(r.task_id, r.selected, r.fits) for r in rows] == [
        (short.id, True, True),
        (long.id, False, False),
    ]
    service.revise_goal(long.id, Goal(title="soon", minutes=60, due=200))
    first = agenda(service.store.read(), 100, 30)[0]
    assert first.task_id == long.id and first.urgent and not first.fits
    waiting = Observation(source="manual", key="reply", kind="waiting", at=110, value="reviewer")
    service.observe(long.id, waiting)
    service.state(short.id, "paused")
    assert not any(r.selected for r in agenda(service.store.read(), 120, 30))
    service.observe(
        long.id, waiting.model_copy(update={"kind": "review", "key": "response", "at": 130})
    )
    assert agenda(service.store.read(), 140, 30)[0].last_checked == 130


def test_replayed_brief_and_four_projections(tmp_path):
    scenario(tmp_path, False)
    service = Service(Repository(tmp_path))
    code = next(t for t in service.store.read().tasks.values() if t.revision == "B")

    def materials(who):
        return json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-m",
                    "meli.personal",
                    "--root",
                    str(tmp_path),
                    "materials",
                    code.id,
                    who,
                ]
            )
        )

    assert materials("owner")["private"] == "私人复盘"
    assert materials("implement")["prior"] == "上个助手认为已解决"
    for audience in ("review", "public"):
        content = materials(audience)
        assert "private" not in content and "prior" not in content
    assert materials("public")["draft"] == "核实改期后的提醒 (B) — 模拟核验：旧时间零次，新时间一次"
    service.observe(
        code.id, Observation(source="git", key="next", kind="revision", value="C", at=10)
    )
    assert draft(service.store.read().tasks[code.id]) is None
    assert materials("public")["draft"] is None
