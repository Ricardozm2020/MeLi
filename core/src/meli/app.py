from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from meli import __version__
from meli.config import Settings
from meli.context import AuditEntry, AuditLog, ContextBroker, ContextPackage, Recipient
from meli.context.audit import SqliteAuditLog
from meli.memory import InMemoryMemoryStore, Memory, MemoryStore, SqliteMemoryStore
from meli.messaging import InMemoryTransport, Message
from meli.storage import Cipher, connect, load_or_create_key


class PreviewRequest(BaseModel):
    task: str
    recipient: Recipient
    memory_ids: list[str] | None = None  # None means all memories are candidates


class MemoryUpdate(BaseModel):
    content: str


class AuditStatus(BaseModel):
    entries: int
    intact: bool


def _build_stores(settings: Settings) -> tuple[MemoryStore, AuditLog]:
    if settings.storage == "memory":
        return InMemoryMemoryStore(), AuditLog()
    conn = connect(settings.db_path)
    cipher = Cipher(load_or_create_key(settings.data_dir, settings.data_key))
    return SqliteMemoryStore(conn, cipher), SqliteAuditLog(conn, cipher)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="meli core", version=__version__)
    # Only the desktop app (Tauri webview, or Vite in development) may call the core.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:1420", "tauri://localhost", "http://tauri.localhost"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    memories, audit_log = _build_stores(settings)
    broker = ContextBroker(audit_log)
    transport = InMemoryTransport()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    # --- memory: everything the agent remembers is visible and editable ---

    @app.get("/v1/memories")
    def list_memories(tag: str | None = None) -> list[Memory]:
        return memories.list(tag)

    @app.post("/v1/memories", status_code=201)
    def add_memory(memory: Memory) -> Memory:
        return memories.add(memory)

    @app.get("/v1/memories/{memory_id}")
    def get_memory(memory_id: str) -> Memory:
        memory = memories.get(memory_id)
        if memory is None:
            raise HTTPException(404, "memory not found")
        return memory

    @app.patch("/v1/memories/{memory_id}")
    def update_memory(memory_id: str, body: MemoryUpdate) -> Memory:
        try:
            return memories.update(memory_id, body.content)
        except KeyError:
            raise HTTPException(404, "memory not found") from None

    @app.delete("/v1/memories/{memory_id}", status_code=204)
    def delete_memory(memory_id: str) -> None:
        if not memories.delete(memory_id):
            raise HTTPException(404, "memory not found")

    # --- context broker: preview what would be shared, and the audit trail ---

    @app.post("/v1/context/preview")
    def preview_context(req: PreviewRequest) -> ContextPackage:
        selected = memories.list()
        if req.memory_ids is not None:
            wanted = set(req.memory_ids)
            selected = [m for m in selected if m.id in wanted]
        return broker.prepare(req.task, req.recipient, [m.as_context() for m in selected])

    @app.get("/v1/audit")
    def audit(recipient: str | None = None) -> list[AuditEntry]:
        return broker.audit.entries(recipient)

    @app.get("/v1/audit/verify")
    def audit_verify() -> AuditStatus:
        return AuditStatus(entries=len(broker.audit.entries()), intact=broker.audit.verify())

    # --- messaging ---

    @app.post("/v1/rooms/{room_id}/messages", status_code=201)
    async def send_message(room_id: str, message: Message) -> Message:
        if message.room_id != room_id:
            raise HTTPException(400, "room_id mismatch")
        await transport.send(message)
        return message

    @app.get("/v1/rooms/{room_id}/messages")
    def room_history(room_id: str) -> list[Message]:
        return transport.history(room_id)

    return app
