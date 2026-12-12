"""Offline replay of an interrupted review. All names, observations and times are synthetic."""

import json

from meli.personal.domain import Commitment, Desk, Evidence, Goal, Observation


def replay(withdraw: bool) -> dict:
    desk = Desk()
    code = desk.add(
        Commitment(
            goal=Goal(title="开源贡献", priority=2),
            objective="核实改期后的提醒",
            acceptance="旧时间零次，新时间一次",
            private="私人复盘",
            prior="上个助手认为已解决",
            revision="A",
        )
    )
    interview = desk.add(
        Commitment(
            goal=Goal(title="面试准备", priority=1),
            objective="整理面试材料",
            acceptance="两份可公开案例",
            private="私人求职笔记",
        )
    )
    code.evidence.append(Evidence(source="test", revision="A", at=1, result="通过", verified=True))
    before = desk.rank(1, 30)[0].goal.title
    review = Observation(source="fixture", key="review", at=2, kind="review", value="请复核")
    code.observe(review)
    repeated = code.observe(review)
    code.observe(Observation(source="fixture", key="push", at=3, kind="revision", value="B"))
    interview.observe(Observation(source="fixture", key="time", at=4, kind="deadline", value="900"))
    after = desk.rank(4, 30)[0].goal.title
    stale = code.verified() is None
    run = code.propose("offline-reviewer", "review")
    code.decide(run, "approve")
    if withdraw:
        code.observe(
            Observation(source="fixture", key="cancel", at=5, kind="withdraw", value="撤回")
        )
    request = code.begin(run, "offline-reviewer")
    if request:
        code.receive(run, "建议核对两个触发时间", 6)
        code.evidence.append(
            Evidence(
                source="simulated-test",
                revision="B",
                at=7,
                verified=True,
                result="模拟核验：旧时间零次，新时间一次",
            )
        )
    return {
        "before": before,
        "after": after,
        "duplicate_accepted": repeated,
        "old_result_expired": stale,
        "review": request.content if request else None,
        "draft": code.materials("public"),
        "status": code.next_step(),
    }


def main() -> None:
    for withdraw in (False, True):
        print(json.dumps(replay(withdraw), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
