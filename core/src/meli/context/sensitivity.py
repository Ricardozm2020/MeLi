from datetime import UTC, datetime
from enum import IntEnum
from uuid import uuid4

from pydantic import BaseModel, Field


class Sensitivity(IntEnum):
    """How sensitive a piece of context is. Higher means more restricted."""

    PUBLIC = 0  # safe to share with any agent (e.g. public repo URL)
    PERSONAL = 1  # about the user, fine for trusted agents (e.g. preferred language)
    SENSITIVE = 2  # needs the user's approval before leaving (e.g. health, finances)
    SECRET = 3  # never leaves the core (e.g. credentials, private keys)


class ContextItem(BaseModel):
    """One unit of personal context that could be handed to another agent."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    content: str
    sensitivity: Sensitivity = Sensitivity.PERSONAL
    source: str = "user"  # where it came from: memory, file path, connector...
    tags: set[str] = Field(default_factory=set)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
