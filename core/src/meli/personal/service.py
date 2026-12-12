"""Commands shared by local clients. Only the runtime starts approved work."""

import time
from collections.abc import Callable
from typing import Literal, Protocol

from pydantic import BaseModel

from meli.personal.domain import Commitment, Decision, Goal, Observation, Proposal, Run
from meli.personal.repository import Entry, Repository


class NewTask(BaseModel):
    goal: Goal
    objective: str
    acceptance: str
    private: str = ""
    prior: str = ""
    revision: str = ""


class Executor(Protocol):
    name: str

    def execute(self, proposal: Proposal) -> str: ...


class Simulator:
    name = "simulator"

    def execute(self, proposal: Proposal) -> str:
        return f"simulation: {proposal.purpose} {proposal.revision}"


def timestamp() -> int:
    return int(time.time())


def find_run(task: Commitment, run_id: str) -> Run:
    for run in task.runs:
        if run.id == run_id:
            return run
    raise KeyError(run_id)


class Service:
    def __init__(
        self,
        store: Repository,
        executor: Executor | None = None,
        clock: Callable[[], int] = timestamp,
    ):
        self.store = store
        self.executor = executor or Simulator()
        self.clock = clock

    def create(self, request: NewTask) -> Commitment:
        with self.store.transaction() as (desk, log):
            task = desk.add(Commitment(**request.model_dump()))
            log.append(Entry(at=self.clock(), event="created", task=task.id))
        return task

    def revise_goal(self, task_id: str, goal: Goal) -> None:
        with self.store.transaction() as (desk, log):
            task = desk.tasks[task_id]
            if task.state in ("withdrawn", "fulfilled"):
                raise ValueError("commitment has ended")
            task.goal = goal
            log.append(Entry(at=self.clock(), event="goal", task=task.id, detail=goal.title))

    def state(
        self, task_id: str, state: Literal["active", "paused", "withdrawn", "fulfilled"]
    ) -> None:
        with self.store.transaction() as (desk, log):
            desk.tasks[task_id].change_state(state)
            log.append(Entry(at=self.clock(), event=state, task=task_id))
        if state == "active":
            self.advance()

    def observe(self, task_id: str, event: Observation) -> bool:
        with self.store.transaction() as (desk, log):
            accepted = desk.tasks[task_id].observe(event)
            if accepted:
                log.append(
                    Entry(at=self.clock(), event=event.kind, task=task_id, detail=event.source)
                )
        return accepted

    def propose(self, task_id: str, purpose: Literal["review", "implement", "verify"]) -> Run:
        with self.store.transaction() as (desk, log):
            run = desk.tasks[task_id].propose(self.executor.name, purpose)
            log.append(
                Entry(
                    at=self.clock(),
                    event="preview",
                    task=task_id,
                    run=run.id,
                    detail=run.proposal.digest(),
                )
            )
        return run

    def decide(
        self, task_id: str, run_id: str, decision: Decision, omit: tuple[str, ...] = ()
    ) -> None:
        with self.store.transaction() as (desk, log):
            task = desk.tasks[task_id]
            run = find_run(task, run_id)
            task.decide(run, decision, omit)
            log.append(
                Entry(
                    at=self.clock(),
                    event=decision,
                    task=task_id,
                    run=run_id,
                    detail=run.grant or "",
                )
            )
        self.advance()

    def restart(self) -> None:
        """Called by the owner process at startup, never by a second client."""
        with self.store.transaction() as (desk, log):
            for task in desk.tasks.values():
                for run in task.runs:
                    if run.status == "started":
                        run.status = "unknown"
                        log.append(
                            Entry(at=self.clock(), event="unknown", task=task.id, run=run.id)
                        )
        self.advance()

    def advance(self) -> None:
        for task in self.store.read().tasks.values():
            for run in task.runs:
                if run.status == "ready":
                    self._dispatch(task.id, run.id)

    def _dispatch(self, task_id: str, run_id: str) -> None:
        with self.store.transaction() as (desk, log):
            task = desk.tasks[task_id]
            run = find_run(task, run_id)
            proposal = task.begin(run, self.executor.name)
            if proposal is not None or run.status == "expired":
                log.append(
                    Entry(
                        at=self.clock(),
                        event=run.status,
                        task=task_id,
                        run=run_id,
                        detail=run.proposal.recipient,
                    )
                )
        if proposal is None:
            return
        receipt = self.executor.execute(proposal)
        with self.store.transaction() as (desk, log):
            task = desk.tasks[task_id]
            task.receive(find_run(task, run_id), receipt, self.clock())
            log.append(Entry(at=self.clock(), event="returned", task=task_id, run=run_id))
