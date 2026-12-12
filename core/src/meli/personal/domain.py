"""Personal commitments. Transitions take observations, never call tools or read a clock."""

import hashlib
import json
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


def identifier() -> str:
    return uuid4().hex


Audience = Literal["owner", "implement", "review", "public"]
Decision = Literal["approve", "partial", "deny"]


class Goal(BaseModel):
    title: str = Field(min_length=1)
    priority: int = 0
    minutes: int = Field(default=15, gt=0)
    due: int | None = None


class Observation(BaseModel):
    source: str
    key: str
    at: int
    kind: Literal["revision", "review", "withdraw", "deadline", "conflict", "waiting"]
    value: str


class Evidence(BaseModel):
    revision: str
    source: str
    at: int
    result: str
    verified: bool = False


class Proposal(BaseModel, frozen=True):
    recipient: str
    purpose: Literal["review", "implement", "verify"]
    revision: str
    content: dict[str, str]

    def digest(self) -> str:
        body = json.dumps(self.model_dump(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(body.encode()).hexdigest()


class Artifact(BaseModel):
    command: str
    environment: str
    version: str
    exit_code: int
    output: str
    elapsed_ms: int
    findings: list[str] = []
    cost_usd: int = 0
    outcome: Literal["analyzed", "passed", "failed", "interrupted", "unavailable"]


class Run(BaseModel):
    artifact: Artifact | None = None
    id: str = Field(default_factory=identifier)
    proposal: Proposal
    status: Literal[
        "pending", "ready", "denied", "expired", "started", "unknown", "returned", "cancelled"
    ] = "pending"
    grant: str | None = None
    decision: Decision | None = None
    receipt: str | None = None


class Experience(BaseModel):
    id: str = Field(default_factory=identifier)
    scope: str
    source: str
    text: str
    confirmed: bool = False
    review_first: bool = False


class FollowUp(BaseModel):
    target: str
    checked: int | None = None
    updated: int | None = None
    version: str = ""
    state: str = ""
    review: str = ""
    error: str = ""


class Commitment(BaseModel):
    id: str = Field(default_factory=identifier)
    goal: Goal
    # Deliberately separate the owner's motive from material cleared for sharing.
    objective: str
    acceptance: str
    private: str = ""
    prior: str = ""
    revision: str = ""
    state: Literal["active", "paused", "withdrawn", "fulfilled"] = "active"
    waiting: bool = False
    conflict: str = ""
    remote: FollowUp | None = None
    directory: str = ""
    directory_cursor: dict[str, str] = {}
    directory_error: str = ""
    notified_due: int | None = None
    resolved_reviews: list[str] = []
    snapshot: dict[str, str] = {}
    observations: list[Observation] = []
    evidence: list[Evidence] = []
    runs: list[Run] = []
    reminders: list[str] = []

    def change_state(self, state: Literal["active", "paused", "withdrawn", "fulfilled"]) -> None:
        if self.state in ("withdrawn", "fulfilled"):
            raise ValueError("commitment has ended")
        self.state = state
        if state in ("withdrawn", "fulfilled"):
            for run in self.runs:
                if run.status in ("pending", "ready"):
                    run.status = "cancelled"

    def observe(self, event: Observation) -> bool:
        if any((e.source, e.key) == (event.source, event.key) for e in self.observations):
            return False
        # Retain the original observation even when a more recent version won.
        outdated = any(
            e.source == event.source and e.kind == event.kind and e.at > event.at
            for e in self.observations
        )
        self.observations.append(event)
        if outdated:
            return False
        if self.state in ("withdrawn", "fulfilled"):
            return False
        if event.kind == "withdraw":
            self.change_state("withdrawn")
        elif event.kind == "revision":
            if self.revision == event.value:
                return False
            self.revision = event.value
            self.snapshot = {}
            for run in self.runs:
                if run.status in ("ready", "pending"):
                    run.status = "expired"
        elif event.kind == "deadline":
            due = int(event.value)
            if due == self.goal.due:
                return False
            self.goal.due = due
        elif event.kind == "conflict":
            if self.conflict == event.value:
                return False
            self.conflict = event.value
            if event.value:
                self.reminders.append(event.value)
        else:
            self.waiting = event.kind == "waiting"
        return True

    def verified(self) -> Evidence | None:
        checks = {r.id for r in self.runs if r.proposal.purpose == "verify" and r.artifact}
        for item in reversed(self.evidence):
            if item.revision == self.revision:
                if item.verified:
                    return item
                if item.source in checks:
                    return None
        return None

    def materials(self, audience: Audience) -> dict[str, str]:
        if self.state != "active" and audience != "owner":
            return {}
        result = {
            "objective": self.objective,
            "acceptance": self.acceptance,
            "revision": self.revision,
        }
        if audience in ("owner", "implement") and self.prior:
            result["prior"] = self.prior
        if audience == "owner":
            result.update(private=self.private, goal=self.goal.title)
        if audience in ("owner", "public") and (proof := self.verified()):
            result["result"] = proof.result
        return result

    def propose(self, recipient: str, purpose: Literal["review", "implement", "verify"]) -> Run:
        if self.state != "active":
            raise ValueError("inactive commitment")
        material = self.materials("review" if purpose == "verify" else purpose)
        run = Run(
            proposal=Proposal(
                recipient=recipient, purpose=purpose, revision=self.revision, content=material
            )
        )
        self.runs.append(run)
        return run

    def decide(self, run: Run, decision: Decision, omit: tuple[str, ...] = ()) -> None:
        if self.state != "active" or run.status != "pending":
            raise ValueError("no pending decision")
        if (
            decision == "partial"
            and "snapshot" in run.proposal.content
            and {"command", "snapshot", "revision"}.intersection(omit)
        ):
            raise ValueError("execution requires the approved snapshot, version and command")
        if decision == "partial":
            allowed = {k: v for k, v in run.proposal.content.items() if k not in omit}
            if not allowed or len(allowed) == len(run.proposal.content):
                raise ValueError("choose a proper subset")
            run.proposal = run.proposal.model_copy(update={"content": allowed})
        run.decision = decision
        if decision == "deny":
            run.status = "denied"
            return
        run.grant = run.proposal.digest()
        run.status = "ready"

    def begin(self, run: Run, recipient: str) -> Proposal | None:
        if run.status != "ready" or self.state != "active":
            return None
        p = run.proposal
        if p.recipient != recipient or p.revision != self.revision or p.digest() != run.grant:
            run.status = "expired"
            return None
        run.status = "started"
        return p

    def receive(self, run: Run, receipt: str, at: int) -> None:
        if run.status not in ("started", "unknown"):
            raise ValueError("action was not dispatched")
        run.receipt = receipt
        run.status = "returned"
        self.evidence.append(
            Evidence(revision=run.proposal.revision, source=run.id, at=at, result=receipt)
        )

    def comparison(self) -> "Comparison":
        current = [r for r in self.runs if r.proposal.revision == self.revision and r.artifact]
        checks = [r.artifact.outcome for r in current if r.proposal.purpose == "verify"]
        actions = {r.proposal.purpose: r for r in current if r.artifact.outcome == "analyzed"}
        result = Comparison(
            recommend_review=checks[-2:] == ["failed", "failed"] and "review" not in actions,
            tests=checks[-1] if checks else "unverified",
            elapsed_ms=sum(r.artifact.elapsed_ms for r in current),
            cost_usd=sum(r.artifact.cost_usd for r in current),
        )
        if "implement" in actions and "review" in actions:
            first, second = actions["implement"], actions["review"]
            baseline = set(first.artifact.findings)
            review = set(second.artifact.findings)
            result.extra = sorted(review - baseline)
            result.repeated = sorted(review & baseline)
            result.only_first = sorted(baseline - review)
            pair = f"{first.id}/{second.id}"
            if baseline != review and pair not in self.resolved_reviews:
                result.question = pair
        return result

    def next_step(self) -> str:
        if self.state != "active":
            return self.state
        if self.conflict:
            return "resolve"
        if self.runs and self.runs[-1].status in ("pending", "ready", "started", "unknown"):
            return self.runs[-1].status
        if self.waiting:
            return "wait"
        comparison = self.comparison()
        if comparison.question:
            return "resolve"
        if comparison.recommend_review:
            return "review"
        return "draft" if self.verified() else "verify"


class Comparison(BaseModel):
    tests: str
    recommend_review: bool
    elapsed_ms: int
    cost_usd: int
    extra: list[str] = []
    repeated: list[str] = []
    only_first: list[str] = []
    question: str = ""


class Desk(BaseModel):
    background: bool = False
    next_check: int = 0
    last_target: str = ""
    tasks: dict[str, Commitment] = {}
    lessons: list[Experience] = []

    def add(self, task: Commitment) -> Commitment:
        self.tasks[task.id] = task
        return task

    def advice(self, scope: str) -> list[str]:
        return [x.text for x in self.lessons if x.confirmed and x.scope == scope]

    def rank(self, now: int, minutes: int) -> list[Commitment]:
        def order(task: Commitment):
            goal = task.goal
            urgent = goal.due is not None and goal.due <= now + minutes * 60
            return (not urgent, goal.minutes > minutes, -goal.priority, goal.minutes)

        return sorted(
            (
                x
                for x in self.tasks.values()
                if x.state == "active" and x.next_step() not in ("wait", "started", "ready")
            ),
            key=order,
        )
