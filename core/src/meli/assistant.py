"""MeLi itself in a room: answers when someone mentions it.

The language model behind MeLi is also a third party, so the memories MeLi
uses to answer go through the same context gateway as any other delegation:
relevant items only, redacted, and sensitive ones only after approval.
"""

from typing import Protocol

from meli.context import (
    ApprovalRequest,
    ApprovalStore,
    ContextBroker,
    Recipient,
    select_relevant,
)
from meli.delegation import render_prompt
from meli.memory import MemoryStore
from meli.messaging import Message, Transport


class Runtime(Protocol):
    async def ask(self, message: str, *, session_key: str = "meli:default") -> str: ...


class Assistant:
    def __init__(
        self,
        runtime: Runtime,
        memories: MemoryStore,
        broker: ContextBroker,
        approvals: ApprovalStore,
        transport: Transport,
        assistant_id: str,
        model: Recipient,
        name: str = "MeLi",
    ) -> None:
        self.runtime = runtime
        self.memories = memories
        self.broker = broker
        self.approvals = approvals
        self.transport = transport
        self.assistant_id = assistant_id
        self.model = model
        self.name = name

    def is_for_me(self, message: Message) -> bool:
        if message.sender_id == self.assistant_id:
            return False
        return (
            self.assistant_id in message.mentions or f"@{self.name}".lower() in message.body.lower()
        )

    async def handle(self, message: Message) -> Message | None:
        """Reply to ``message`` if it mentions MeLi. Returns the reply sent."""
        if not self.is_for_me(message):
            return None
        task = message.body
        candidates = [m.as_context() for m in self.memories.list()]
        package = self.broker.prepare(task, self.model, select_relevant(task, candidates))
        if package.pending_approval:
            approval = self.approvals.save(
                ApprovalRequest(
                    task=task,
                    recipient=self.model,
                    candidate_ids=[i.id for i in package.shared + package.pending_approval],
                    pending_ids=[i.id for i in package.pending_approval],
                    package=package,
                )
            )
            body = (
                f"To answer this I would use {len(package.pending_approval)} sensitive "
                f"memor{'y' if len(package.pending_approval) == 1 else 'ies'}. "
                f"Approve request {approval.id[:8]} in MeLi and ask again."
            )
        else:
            body = await self.runtime.ask(
                render_prompt(task, package.shared), session_key=f"room:{message.room_id}"
            )
        reply = Message(room_id=message.room_id, sender_id=self.assistant_id, body=body)
        await self.transport.send(reply)
        return reply
