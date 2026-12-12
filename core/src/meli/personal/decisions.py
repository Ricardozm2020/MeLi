"""Local observations and explanations. No remote lookups or automatic delivery."""

import subprocess
from pathlib import Path

from pydantic import BaseModel

from meli.context import ContextBroker
from meli.personal.domain import Commitment, Comparison, Desk, Experience, Observation


def git_snapshot(directory: Path, at: int) -> Observation:
    root = directory.resolve(strict=True)
    head = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", "HEAD^{commit}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Observation(source=f"git:{root}", key=f"{at}:{head}", at=at, kind="revision", value=head)


class Recommendation(BaseModel):
    task_id: str
    step: str
    priority: int
    minutes: int
    due: int | None
    urgent: bool
    fits: bool
    stale: bool
    selected: bool
    last_checked: int | None
    comparison: Comparison
    advice: list[str]
    correction: Experience | None


def agenda(desk: Desk, now: int, minutes: int) -> list[Recommendation]:
    ranked = desk.rank(now, minutes)
    included = {task.id for task in ranked}
    rest = [task for task in desk.tasks.values() if task.id not in included]
    result = []
    for index, task in enumerate([*ranked, *rest]):
        goal = task.goal
        step = task.next_step()
        prefer_review = any(
            x.review_first and x.scope == goal.title and (x.source == task.id or x.confirmed)
            for x in desk.lessons
        )
        reviewed = any(
            r.proposal.purpose == "review"
            and r.proposal.revision == task.revision
            and r.status in ("returned", "denied")
            for r in task.runs
        )
        if step == "verify" and prefer_review and not reviewed:
            step = "review"
        result.append(
            Recommendation(
                task_id=task.id,
                step=step,
                comparison=task.comparison(),
                advice=desk.advice(goal.title),
                correction=next(
                    (x for x in desk.lessons if x.source == task.id and x.scope == goal.title), None
                ),
                priority=goal.priority,
                minutes=goal.minutes,
                due=goal.due,
                urgent=goal.due is not None and goal.due <= now + minutes * 60,
                fits=goal.minutes <= minutes,
                stale=task.verified() is None
                and any(item.verified and item.revision != task.revision for item in task.evidence),
                selected=index == 0 and bool(ranked),
                last_checked=max(
                    (item.at for item in [*task.observations, *task.evidence]), default=None
                ),
            )
        )
    return result


def project(task: Commitment, audience: str) -> dict[str, str]:
    fields = task.materials(audience)
    return fields if audience == "owner" else ContextBroker.delivery(fields)


def draft(task: Commitment) -> str | None:
    """Use the public projection only. Never copy a private incident note into the draft."""
    fields = project(task, "public")
    if task.next_step() != "draft" or "result" not in fields:
        return None
    return f"{fields['objective']} ({fields['revision']}) — {fields['result']}"
