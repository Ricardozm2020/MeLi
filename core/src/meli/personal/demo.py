"""Replay a busy evening in a new temporary home. No network or model keys."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from meli.personal.decisions import agenda
from meli.personal.domain import Evidence, Goal, Observation
from meli.personal.repository import Repository
from meli.personal.service import NewTask, Service


def replay(withdraw: bool) -> dict:
    with TemporaryDirectory() as directory:
        return scenario(Path(directory), withdraw)


def scenario(root: Path, withdraw: bool) -> dict:
    service = Service(Repository(root), clock=lambda: 1)
    code = service.create(
        NewTask(
            goal=Goal(title="开源贡献", priority=2),
            objective="核实改期后的提醒",
            acceptance="旧时间零次，新时间一次",
            private="私人复盘",
            prior="上个助手认为已解决",
            revision="A",
        )
    )
    interview = service.create(
        NewTask(
            goal=Goal(title="面试准备", priority=1),
            objective="整理面试材料",
            acceptance="两份可公开案例",
            private="私人求职笔记",
        )
    )
    with service.store.transaction() as (desk, _):
        desk.tasks[code.id].evidence.append(
            Evidence(source="test", revision="A", at=1, result="通过", verified=True)
        )
    before = service.store.read().rank(1, 30)[0].goal.title
    review = Observation(source="fixture", key="review", at=2, kind="review", value="请复核")
    service.observe(code.id, review)
    repeated = service.observe(code.id, review)
    service.observe(
        code.id, Observation(source="fixture", key="push", at=3, kind="revision", value="B")
    )
    service.observe(
        interview.id, Observation(source="fixture", key="time", at=4, kind="deadline", value="900")
    )
    service = Service(Repository(root), clock=lambda: 5)
    service.restart()
    current = service.store.read()
    plan = agenda(current, 5, 30)
    after = current.tasks[plan[0].task_id].goal.title
    stale = next(row.stale for row in plan if row.task_id == code.id)
    run = service.propose(code.id, "review")
    if withdraw:
        service.observe(
            code.id,
            Observation(source="fixture", key="cancel", at=5, kind="withdraw", value="撤回"),
        )
    else:
        service.decide(code.id, run.id, "approve")
        with service.store.transaction() as (desk, _):
            desk.tasks[code.id].evidence.append(
                Evidence(
                    source="simulated-test",
                    revision="B",
                    at=7,
                    verified=True,
                    result="模拟核验：旧时间零次，新时间一次",
                )
            )
    task = service.store.read().tasks[code.id]
    sent = any(
        entry.run == run.id and entry.event == "started" for entry in service.store.history()
    )
    return {
        "before": before,
        "after": after,
        "duplicate_accepted": repeated,
        "old_result_expired": stale,
        "review": run.proposal.content if sent else None,
        "draft": task.materials("public"),
        "status": task.next_step(),
    }


def main() -> None:
    for withdraw in (False, True):
        print(json.dumps(replay(withdraw), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
