import re
from collections.abc import Iterable

from pydantic import BaseModel

from meli.context.audit import AuditEntry, AuditLog
from meli.context.redaction import redact
from meli.context.sensitivity import ContextItem, Sensitivity


class Recipient(BaseModel):
    """An agent that may receive context, e.g. Claude Code or Codex."""

    name: str
    # The most sensitive level this recipient may receive without asking.
    trust_ceiling: Sensitivity = Sensitivity.PUBLIC


class RedactionNote(BaseModel):
    item_id: str
    kind: str
    count: int


class ContextPackage(BaseModel):
    """The minimal context prepared for one delegated task."""

    recipient: str
    task: str
    shared: list[ContextItem]
    withheld: list[ContextItem]
    pending_approval: list[ContextItem]
    redactions: list[RedactionNote] = []


class ContextBroker:
    """Builds the minimal context package for a task and records the disclosure.

    Rules:
    - SECRET items never leave, and neither do items the user denied.
    - Items at or below the recipient's trust ceiling are shared.
    - Items above the ceiling (but not SECRET) wait for the user's approval,
      unless already approved for this task.
    - Everything shared is passed through ``redact`` first, so a credential
      or contact detail pasted into an ordinary memory still does not leak.

    Relevance selection (which items the task actually needs) is a separate
    step that runs before this one; the broker only enforces policy.
    """

    def __init__(self, audit: AuditLog | None = None) -> None:
        self.audit = audit or AuditLog()

    @staticmethod
    def delivery(content: dict[str, str]) -> dict[str, str]:
        """Only hand off fields explicitly projected by the personal runtime."""
        allowed = {"objective", "acceptance", "revision", "prior", "result", "snapshot", "command"}
        if content.keys() - allowed:
            raise ValueError("unapproved field in delivery")
        return {key: redact(value)[0] for key, value in content.items()}

    @staticmethod
    def check_snapshot(files: dict[str, str]) -> None:
        # Never edit executable bytes under an approved digest.
        if any(redact(body)[1] for body in files.values()):
            raise ValueError("Remove sensitive values from the selected files before handoff")

    @staticmethod
    def github_requests(target: str) -> tuple[str, str]:
        """The complete outbound scope for one anonymous read."""
        match = re.fullmatch(
            r"([a-zA-Z0-9][a-zA-Z0-9-]*)/([a-zA-Z0-9_-][a-zA-Z0-9_.-]*)#([1-9][0-9]*)", target
        )
        if not match or redact(target)[1]:
            raise ValueError("Expected a public owner/repository#number")
        owner, repo, number = match.groups()
        url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{number}"
        return url, url + "/reviews?per_page=100"

    def prepare(
        self,
        task: str,
        recipient: Recipient,
        candidates: Iterable[ContextItem],
        approved_ids: set[str] | None = None,
        denied_ids: set[str] | None = None,
    ) -> ContextPackage:
        approved_ids = approved_ids or set()
        denied_ids = denied_ids or set()
        shared: list[ContextItem] = []
        withheld: list[ContextItem] = []
        pending: list[ContextItem] = []
        notes: list[RedactionNote] = []

        for item in candidates:
            if item.sensitivity >= Sensitivity.SECRET or item.id in denied_ids:
                withheld.append(item)
            elif item.sensitivity <= recipient.trust_ceiling or item.id in approved_ids:
                clean, found = redact(item.content)
                notes += [RedactionNote(item_id=item.id, kind=r.kind, count=r.count) for r in found]
                shared.append(item.model_copy(update={"content": clean}) if found else item)
            else:
                pending.append(item)

        package = ContextPackage(
            recipient=recipient.name,
            task=task,
            shared=shared,
            withheld=withheld,
            pending_approval=pending,
            redactions=notes,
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
