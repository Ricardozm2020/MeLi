from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from meli import __version__
from meli.assistant import Assistant, Runtime
from meli.config import Settings
from meli.context import (
    ApprovalRequest,
    ApprovalStatus,
    ApprovalStore,
    AuditEntry,
    AuditLog,
    ContextBroker,
    ContextPackage,
    Recipient,
    Sensitivity,
    SqliteApprovalStore,
    SqliteAuditLog,
    select_relevant,
)
from meli.delegation import AcpAgent, AcpError, AcpEvent
from meli.memory import InMemoryMemoryStore, Memory, MemoryStore, SqliteMemoryStore
from meli.messaging import InMemoryTransport, MatrixClient, MatrixTransport, Message, Transport
from meli.storage import Cipher, connect, load_or_create_key


class PreviewRequest(BaseModel):
    task: str
    recipient: Recipient
    memory_ids: list[str] | None = None  # None means all memories are candidates


class MemoryUpdate(BaseModel):
    content: str


class DelegationRequest(BaseModel):
    task: str
    recipient: Recipient
    pinned_memory_ids: list[str] = []  # always included, chosen by the user
    limit: int = 10


class DelegationPlan(BaseModel):
    package: ContextPackage
    approval: ApprovalRequest | None = None  # set when something needs a decision


class RunRequest(DelegationRequest):
    agent: str  # a name from settings.agents
    approval_id: str | None = None  # run a package the user already decided on
    cwd: str | None = None


class RunResult(BaseModel):
    package: ContextPackage
    approval: ApprovalRequest | None = None
    output: str | None = None  # None while waiting for approval
    events: list[AcpEvent] = []


class Decision(BaseModel):
    approve: list[str] = []  # pending item ids to release; the rest are denied


class NewRoom(BaseModel):
    name: str
    invite: list[str] = []  # Matrix user ids


class RoomCreated(BaseModel):
    room_id: str


class AuditStatus(BaseModel):
    entries: int
    intact: bool


def _build_stores(settings: Settings) -> tuple[MemoryStore, AuditLog, ApprovalStore]:
    if settings.storage == "memory":
        return InMemoryMemoryStore(), AuditLog(), ApprovalStore()
    conn = connect(settings.db_path)
    cipher = Cipher(load_or_create_key(settings.data_dir, settings.data_key))
    return (
        SqliteMemoryStore(conn, cipher),
        SqliteAuditLog(conn, cipher),
        SqliteApprovalStore(conn, cipher),
    )


def create_app(settings: Settings | None = None, runtime: Runtime | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="meli core", version=__version__)
    # Only the desktop app (Tauri webview, or Vite in development) may call the core.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:1420", "tauri://localhost", "http://tauri.localhost"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    memories, audit_log, approvals = _build_stores(settings)
    broker = ContextBroker(audit_log)
    transports: list[Transport] = []

    async def get_transport() -> Transport:
        if transports:
            return transports[0]
        if settings.matrix_homeserver is None:
            transports.append(InMemoryTransport())
        elif settings.matrix_access_token is not None:
            client = MatrixClient(
                settings.matrix_homeserver,
                settings.matrix_access_token.get_secret_value(),
                settings.matrix_user or "",
            )
            transports.append(MatrixTransport(client))
        else:
            if not (settings.matrix_user and settings.matrix_password):
                raise HTTPException(500, "Matrix needs an access token or a user and password")
            client = await MatrixClient.login(
                settings.matrix_homeserver,
                settings.matrix_user,
                settings.matrix_password.get_secret_value(),
            )
            transports.append(MatrixTransport(client))
        return transports[0]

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

    # --- delegation: relevant context, policy, and the user's approval ---

    @app.post("/v1/delegations/prepare")
    def prepare_delegation(req: DelegationRequest) -> DelegationPlan:
        candidates = [m.as_context() for m in memories.list()]
        selected = select_relevant(req.task, candidates, req.limit, set(req.pinned_memory_ids))
        package = broker.prepare(req.task, req.recipient, selected)
        if not package.pending_approval:
            return DelegationPlan(package=package)
        approval = approvals.save(
            ApprovalRequest(
                task=req.task,
                recipient=req.recipient,
                candidate_ids=[i.id for i in selected],
                pending_ids=[i.id for i in package.pending_approval],
                package=package,
            )
        )
        return DelegationPlan(package=package, approval=approval)

    @app.post("/v1/delegations/run")
    async def run_delegation(req: RunRequest) -> RunResult:
        command = settings.agents.get(req.agent)
        if command is None:
            raise HTTPException(400, f"unknown agent: {req.agent}")
        if req.approval_id:
            approval = approvals.get(req.approval_id)
            if approval is None or approval.package is None:
                raise HTTPException(404, "approval not found")
            if approval.status == ApprovalStatus.PENDING:
                raise HTTPException(409, "approval is still pending")
            plan = DelegationPlan(package=approval.package, approval=approval)
        else:
            plan = prepare_delegation(req)
            if plan.approval is not None:
                return RunResult(package=plan.package, approval=plan.approval)
        cwd = Path(req.cwd) if req.cwd else (settings.workspace_dir or settings.data_dir / "work")
        cwd.mkdir(parents=True, exist_ok=True)
        agent = AcpAgent(command, req.recipient, cwd)
        try:
            output = await agent.run(plan.package.task, plan.package.shared)
        except (AcpError, OSError, TimeoutError) as e:
            raise HTTPException(502, f"agent failed: {e}") from e
        return RunResult(
            package=plan.package, approval=plan.approval, output=output, events=agent.events
        )

    @app.get("/v1/approvals/{approval_id}")
    def get_approval(approval_id: str) -> ApprovalRequest:
        req = approvals.get(approval_id)
        if req is None:
            raise HTTPException(404, "approval not found")
        return req

    @app.get("/v1/approvals")
    def list_approvals(status: ApprovalStatus | None = None) -> list[ApprovalRequest]:
        return approvals.list(status)

    @app.post("/v1/approvals/{approval_id}/decision")
    def decide(approval_id: str, body: Decision) -> DelegationPlan:
        req = approvals.get(approval_id)
        if req is None:
            raise HTTPException(404, "approval not found")
        if req.status != ApprovalStatus.PENDING:
            raise HTTPException(409, f"already {req.status.value}")
        req = req.decide(set(body.approve))
        wanted = set(req.candidate_ids)
        candidates = [m.as_context() for m in memories.list() if m.id in wanted]
        package = broker.prepare(
            req.task, req.recipient, candidates, set(req.approved_ids), set(req.denied_ids)
        )
        req = approvals.save(req.model_copy(update={"package": package}))
        return DelegationPlan(package=package, approval=req)

    @app.get("/v1/audit")
    def audit(recipient: str | None = None) -> list[AuditEntry]:
        return broker.audit.entries(recipient)

    @app.get("/v1/audit/verify")
    def audit_verify() -> AuditStatus:
        return AuditStatus(entries=len(broker.audit.entries()), intact=broker.audit.verify())

    # --- messaging ---

    @app.post("/v1/rooms", status_code=201)
    async def create_room(body: NewRoom) -> RoomCreated:
        transport = await get_transport()
        return RoomCreated(room_id=await transport.create_room(body.name, body.invite))

    @app.post("/v1/rooms/{room_id}/messages", status_code=201)
    async def send_message(room_id: str, message: Message) -> Message:
        if message.room_id != room_id:
            raise HTTPException(400, "room_id mismatch")
        transport = await get_transport()
        await transport.send(message)
        if runtime is not None:
            assistant = Assistant(
                runtime,
                memories,
                broker,
                approvals,
                transport,
                settings.assistant_id,
                Recipient(name="model", trust_ceiling=Sensitivity(settings.model_trust_ceiling)),
            )
            await assistant.handle(message)
        return message

    @app.get("/v1/rooms/{room_id}/messages")
    async def room_history(room_id: str, limit: int = 50) -> list[Message]:
        return await (await get_transport()).history(room_id, limit)

    return app
