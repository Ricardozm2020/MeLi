from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from pydantic import BaseModel, Field

from meli.context.sensitivity import ContextItem, Sensitivity


class Memory(BaseModel):
    """Something the agent remembers about the user.

    ``evidence`` keeps the provenance, so the agent can answer
    "why do you think that?" and the user can correct or delete it.
    """

    id: str = Field(default_factory=lambda: uuid4().hex)
    content: str
    sensitivity: Sensitivity = Sensitivity.PERSONAL
    evidence: list[str] = Field(default_factory=list)  # message ids, files, notes
    tags: set[str] = Field(default_factory=set)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def as_context(self) -> ContextItem:
        return ContextItem(
            id=self.id,
            content=self.content,
            sensitivity=self.sensitivity,
            source=f"memory:{self.id}",
            tags=self.tags,
        )


class MemoryStore(Protocol):
    def add(self, memory: Memory) -> Memory: ...
    def get(self, memory_id: str) -> Memory | None: ...
    def list(self, tag: str | None = None) -> list[Memory]: ...
    def update(self, memory_id: str, content: str) -> Memory: ...
    def delete(self, memory_id: str) -> bool: ...


class InMemoryMemoryStore:
    """Reference implementation. A local SQLite (encrypted at rest) store comes next."""

    def __init__(self) -> None:
        self._items: dict[str, Memory] = {}

    def add(self, memory: Memory) -> Memory:
        self._items[memory.id] = memory
        return memory

    def get(self, memory_id: str) -> Memory | None:
        return self._items.get(memory_id)

    def list(self, tag: str | None = None) -> list[Memory]:
        items = list(self._items.values())
        return [m for m in items if tag in m.tags] if tag else items

    def update(self, memory_id: str, content: str) -> Memory:
        memory = self._items[memory_id]
        updated = memory.model_copy(update={"content": content, "updated_at": datetime.now(UTC)})
        self._items[memory_id] = updated
        return updated

    def delete(self, memory_id: str) -> bool:
        return self._items.pop(memory_id, None) is not None
