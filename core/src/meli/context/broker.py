from collections.abc import Iterable

from pydantic import BaseModel

from meli.context.audit import AuditEntry, AuditLog
from meli.context.sensitivity import ContextItem, Sensitivity


class Recipient(BaseModel):
    """An agent that may receive context, e.g. Claude Code or Codex."""

    name: str
    # The most sensitive level this recipient may receive without asking.
    trust_ceiling: Sensitivity = Sensitivity.PUBLIC


class ContextPackage(BaseModel):
    """The minimal context prepared for one delegated task."""

    recipient: str
    task: str
    shared: list[ContextItem]
    withheld: list[ContextItem]
    pending_approval: list[ContextItem]


class ContextBroker:
    """Builds the minimal context package for a task and records the disclosure.

    Rules (deliberately simple for now):
    - SECRET items never leave.
    - Items at or below the recipient's trust ceiling are shared.
    - Items above the ceiling (but not SECRET) wait for the user's approval,
      unless already approved for this task.

    Relevance selection (which items the task actually needs) is a separate
    step that should run before this one; the broker only enforces policy.
    """

    def __init__(self, audit: AuditLog | None = None) -> None:
        self.audit = audit or AuditLog()

    def prepare(
        self,
        task: str,
        recipient: Recipient,
        candidates: Iterable[ContextItem],
        approved_ids: set[str] | None = None,
    ) -> ContextPackage:
        approved_ids = approved_ids or set()
        shared: list[ContextItem] = []
        withheld: list[ContextItem] = []
        pending: list[ContextItem] = []

        for item in candidates:
            if item.sensitivity >= Sensitivity.SECRET:
                withheld.append(item)
            elif item.sensitivity <= recipient.trust_ceiling or item.id in approved_ids:
                shared.append(item)
            else:
                pending.append(item)

        package = ContextPackage(
            recipient=recipient.name,
            task=task,
            shared=shared,
            withheld=withheld,
            pending_approval=pending,
        )
        self.audit.record(
            AuditEntry(
                recipient=recipient.name,
                task=task,
                shared=[i.id for i in shared],
                withheld=[i.id for i in withheld],
                pending_approval=[i.id for i in pending],
            )
        )
        return package
