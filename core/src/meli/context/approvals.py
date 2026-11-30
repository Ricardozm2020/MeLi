import json
import sqlite3
import threading
from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field

from meli.context.broker import ContextPackage, Recipient
from meli.storage.crypto import Cipher


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"  # every pending item approved
    PARTIAL = "partial"  # some approved, some denied
    DENIED = "denied"  # nothing approved


class ApprovalRequest(BaseModel):
    """A delegation waiting for the user to approve sensitive context."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    status: ApprovalStatus = ApprovalStatus.PENDING
    task: str
    recipient: Recipient
    candidate_ids: list[str]  # everything the package was built from
    pending_ids: list[str]  # the items that need a decision
    approved_ids: list[str] = []
    denied_ids: list[str] = []
    decided_at: datetime | None = None
    # What the user is deciding on (shared items already redacted). Kept so the
    # UI can show the request without re-running the broker.
    package: ContextPackage | None = None

    def decide(self, approve: set[str]) -> "ApprovalRequest":
        approved = [i for i in self.pending_ids if i in approve]
        denied = [i for i in self.pending_ids if i not in approve]
        if not denied:
            status = ApprovalStatus.APPROVED
        elif not approved:
            status = ApprovalStatus.DENIED
        else:
            status = ApprovalStatus.PARTIAL
        return self.model_copy(
            update={
                "status": status,
                "approved_ids": approved,
                "denied_ids": denied,
                "decided_at": datetime.now(UTC),
            }
        )


class ApprovalStore:
    def __init__(self) -> None:
        self._items: dict[str, ApprovalRequest] = {}

    def save(self, req: ApprovalRequest) -> ApprovalRequest:
        self._items[req.id] = req
        return req

    def get(self, req_id: str) -> ApprovalRequest | None:
        return self._items.get(req_id)

    def list(self, status: ApprovalStatus | None = None) -> list[ApprovalRequest]:
        items = sorted(self._items.values(), key=lambda r: r.created_at)
        return [r for r in items if status is None or r.status == status]


class SqliteApprovalStore(ApprovalStore):
    """Approval requests in SQLite; the body (task, item ids) is encrypted."""

    def __init__(self, conn: sqlite3.Connection, cipher: Cipher) -> None:
        self._conn = conn
        self._cipher = cipher
        self._lock = threading.Lock()

    def save(self, req: ApprovalRequest) -> ApprovalRequest:
        body = self._cipher.encrypt(req.model_dump_json(), req.id)
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO approvals VALUES (?, ?, ?, ?)",
                (req.id, req.created_at.isoformat(), req.status.value, body),
            )
        return req

    def _load(self, req_id: str, body: bytes) -> ApprovalRequest:
        return ApprovalRequest.model_validate(json.loads(self._cipher.decrypt(body, req_id)))

    def get(self, req_id: str) -> ApprovalRequest | None:
        row = self._conn.execute(
            "SELECT id, body FROM approvals WHERE id = ?", (req_id,)
        ).fetchone()
        return self._load(*row) if row else None

    def list(self, status: ApprovalStatus | None = None) -> list[ApprovalRequest]:
        sql, args = "SELECT id, body FROM approvals", ()
        if status is not None:
            sql, args = sql + " WHERE status = ?", (status.value,)
        rows = self._conn.execute(sql + " ORDER BY created_at", args).fetchall()
        return [self._load(*r) for r in rows]
