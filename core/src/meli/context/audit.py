from datetime import UTC, datetime

from pydantic import BaseModel, Field


class AuditEntry(BaseModel):
    """A record of context that left (or was held back from) the core."""

    at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    recipient: str
    task: str
    shared: list[str]  # ContextItem ids
    withheld: list[str]
    pending_approval: list[str]


class AuditLog:
    """Append-only log of every context disclosure.

    In-memory for now; the persistent version should be an append-only file
    or table the user can browse from the desktop app.
    """

    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def record(self, entry: AuditEntry) -> None:
        self._entries.append(entry)

    def entries(self, recipient: str | None = None) -> list[AuditEntry]:
        if recipient is None:
            return list(self._entries)
        return [e for e in self._entries if e.recipient == recipient]
