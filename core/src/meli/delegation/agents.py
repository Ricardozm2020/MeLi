from typing import Protocol

from pydantic import BaseModel

from meli.context.broker import ContextBroker, ContextPackage, Recipient
from meli.context.sensitivity import ContextItem


class DelegationResult(BaseModel):
    package: ContextPackage
    output: str | None = None  # None while items are waiting for approval


class ExternalAgent(Protocol):
    """Another agent the personal agent can hand work to.

    The planned implementation speaks ACP (Agent Client Protocol), which has
    adapters for Claude Code and Codex, so the personal agent controls exactly
    what the other agent is told rather than shelling out with a raw prompt.
    """

    recipient: Recipient

    async def run(self, task: str, context: list[ContextItem]) -> str: ...


async def delegate(
    agent: ExternalAgent,
    task: str,
    candidates: list[ContextItem],
    broker: ContextBroker,
    approved_ids: set[str] | None = None,
) -> DelegationResult:
    """Send a task with only the context the broker allows.

    If anything is waiting for approval, nothing is sent yet: the caller asks
    the user, then calls again with ``approved_ids``.
    """
    package = broker.prepare(task, agent.recipient, candidates, approved_ids)
    if package.pending_approval:
        return DelegationResult(package=package)
    output = await agent.run(task, package.shared)
    return DelegationResult(package=package, output=output)
