from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field


class ParticipantKind(StrEnum):
    HUMAN = "human"
    AGENT = "agent"


class Participant(BaseModel):
    """A human or an agent. Both use the same messaging system on equal terms."""

    id: str
    display_name: str
    kind: ParticipantKind


class Room(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex)
    name: str
    members: list[str] = Field(default_factory=list)  # participant ids
    end_to_end_encrypted: bool = True


class Message(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex)
    room_id: str
    sender_id: str
    body: str
    mentions: list[str] = Field(default_factory=list)  # participant ids
    sent_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
