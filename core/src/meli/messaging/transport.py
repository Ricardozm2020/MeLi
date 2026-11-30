import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from meli.messaging.models import Message


class Transport(Protocol):
    """Where messages actually travel.

    The core only talks to this interface. Implementations:
    - ``InMemoryTransport``: local development and tests (below).
    - ``MatrixTransport``: a Matrix homeserver (self-hostable). End-to-end
      encryption is the next step for it.
    External IM apps (Feishu, Telegram...) can be bridged later, but they are
    not the product's own messaging system.
    """

    async def create_room(self, name: str, invite: list[str]) -> str: ...
    async def send(self, message: Message) -> None: ...
    async def history(self, room_id: str, limit: int = 50) -> list[Message]: ...
    def subscribe(self, room_id: str) -> AsyncIterator[Message]: ...


class InMemoryTransport:
    def __init__(self) -> None:
        self._history: dict[str, list[Message]] = defaultdict(list)
        self._subscribers: dict[str, list[asyncio.Queue[Message]]] = defaultdict(list)

    async def create_room(self, name: str, invite: list[str]) -> str:
        return uuid4().hex

    async def send(self, message: Message) -> None:
        self._history[message.room_id].append(message)
        for queue in self._subscribers[message.room_id]:
            queue.put_nowait(message)

    async def history(self, room_id: str, limit: int = 50) -> list[Message]:
        return self._history[room_id][-limit:]

    async def subscribe(self, room_id: str) -> AsyncIterator[Message]:
        queue: asyncio.Queue[Message] = asyncio.Queue()
        self._subscribers[room_id].append(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            self._subscribers[room_id].remove(queue)
