"""Paired choices with synthetic observations; no running server, clock or keys."""

import ast
from pathlib import Path

import pytest

from meli.personal import domain
from meli.personal.demo import replay
from meli.personal.domain import Commitment, Desk, Evidence, Experience, Goal, Observation


@pytest.fixture
def task():
    return Commitment(
        goal=Goal(title="private title"),
        objective="calendar",
        acceptance="one reminder",
        private="salary",
        prior="old theory",
        revision="A",
    )


def event(kind, value=""):
    return Observation(source="fixture", key=kind, at=20, kind=kind, value=value)


def approve(task):
    run = task.propose("R", "review")
    task.decide(run, "approve")
    return run


def test_e01_priority_changes_without_dropping_work(task):
    desk = Desk()
    desk.add(task)
    other = desk.add(
        Commitment(
            goal=Goal(title="interview", priority=-1), objective="prepare", acceptance="two cases"
        )
    )
    assert desk.rank(0, 30) == [task, other]
    other.goal.priority = 2
    assert desk.rank(0, 30) == [other, task]


def test_e02_withdrawal_stops_dispatch(task):
    run = approve(task)
    assert run.status == "ready"
    task.observe(event("withdraw"))
    assert task.begin(run, "R") is None
    assert (task.state, run.status) == ("withdrawn", "cancelled")


def test_e03_only_current_evidence_is_citable(task):
    task.evidence.append(Evidence(revision="A", source="test", at=10, result="ok", verified=True))
    assert task.materials("public")["result"] == "ok"
    task.observe(event("revision", "B"))
    assert task.verified() is None and task.next_step() == "verify"
    assert "result" not in task.materials("public")
    assert task.evidence[0].revision == "A"


def test_e04_repeat_delivery_has_no_effect(task):
    observed = event("review")
    assert task.observe(observed)
    before = task.model_dump()
    assert not task.observe(observed)
    assert task.model_dump() == before


@pytest.mark.parametrize("change", ["recipient", "body", "revision"])
def test_e05_authorization_is_specific(task, change):
    run = approve(task)
    if change == "body":
        run.proposal.content["objective"] = "other"
    if change == "revision":
        task.observe(event("revision", "B"))
    assert task.begin(run, "X" if change == "recipient" else "R") is None
    assert run.status == "expired"


def test_e06_public_draft_omits_owner_context(task):
    assert task.materials("owner")["private"] == "salary"
    assert task.materials("public") == dict(
        objective="calendar", acceptance="one reminder", revision="A"
    )


def test_e07_review_is_blind_to_prior_judgment(task):
    assert task.materials("implement")["prior"] == "old theory"
    assert task.materials("review") == dict(
        objective="calendar", acceptance="one reminder", revision="A"
    )


def test_e08_only_unstarted_steps_can_run(task):
    run = approve(task)
    assert task.begin(run, "R") == run.proposal
    assert task.begin(run, "R") is None
    run.status = "unknown"
    assert task.begin(run, "R") is None and task.next_step() == "unknown"


def test_e09_tool_claim_is_not_proof(task):
    run = approve(task)
    task.begin(run, "R")
    task.receive(run, "passed", 1)
    assert task.verified() is None and task.next_step() == "verify"
    task.evidence.append(
        Evidence(revision="A", source="test", at=2, result="1 passed", verified=True)
    )
    assert task.next_step() == "draft" and task.verified().source == "test"


def test_e10_learning_needs_confirmation_and_scope():
    desk = Desk(lessons=[Experience(scope="work", source="owner", text="review")])
    assert desk.advice("work") == []
    desk.lessons[0].confirmed = True
    assert desk.advice("work") == ["review"]
    assert desk.advice("home") == []


def test_e11_remind_only_on_new_conflict(task):
    task.observe(event("revision", "A"))
    assert task.reminders == []
    task.observe(event("conflict", "mismatch"))
    task.observe(event("conflict", "mismatch").model_copy(update={"key": "second"}))
    assert task.reminders == ["mismatch"] and task.next_step() == "resolve"


def test_e12_late_completion_does_not_reopen(task):
    run = approve(task)
    task.begin(run, "R")
    task.change_state("withdrawn")
    task.receive(run, "late", 30)
    assert run.receipt == "late"
    assert task.next_step() == "withdrawn" and task.materials("review") == {}
    with pytest.raises(ValueError, match="ended"):
        task.change_state("active")


def test_partial_approval_and_denial(task):
    run = task.propose("R", "implement")
    task.decide(run, "partial", ("prior",))
    assert task.begin(run, "R").content == task.materials("review")
    denied = task.propose("R", "review")
    task.decide(denied, "deny")
    assert task.begin(denied, "R") is None
    assert denied.status == "denied" and task.state == "active"


@pytest.mark.parametrize("withdraw", [False, True])
def test_complete_replay(withdraw):
    outcome = replay(withdraw)
    assert (outcome["before"], outcome["after"]) == ("开源贡献", "面试准备")
    assert outcome["duplicate_accepted"] is False
    assert outcome["old_result_expired"] is True
    if withdraw:
        assert (outcome["review"], outcome["draft"], outcome["status"]) == (None, {}, "withdrawn")
    else:
        assert outcome["review"] == dict(
            objective="核实改期后的提醒", acceptance="旧时间零次，新时间一次", revision="B"
        )
        assert outcome["draft"] == {
            **outcome["review"],
            "result": "模拟核验：旧时间零次，新时间一次",
        }
        assert outcome["status"] == "draft"


def test_domain_has_no_io_or_adapter_dependencies():
    tree = ast.parse(Path(domain.__file__).read_text())
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            imports.add(node.module)
        elif isinstance(node, ast.Import):
            imports.update(a.name for a in node.names)
    assert imports <= {"typing", "uuid", "json", "hashlib", "pydantic"}
    assert not any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id in {"open", "exec", "eval", "__import__"}
        for n in ast.walk(tree)
    )
