"""Local desktop transport. The CLI and HTTP adapters share the same commands."""

import asyncio
import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from meli.personal.decisions import Recommendation, agenda, draft, project
from meli.personal.domain import Audience, Commitment, Decision, Experience, Goal, Observation, Run
from meli.personal.ipc import command_server
from meli.personal.monitor import Monitor, Source
from meli.personal.repository import Entry, Repository
from meli.personal.service import NewTask, Service

ORIGINS = ["http://localhost:1420", "tauri://localhost", "http://tauri.localhost"]


class Board(BaseModel):
    background: bool
    instance: int
    tasks: dict[str, Commitment]
    recommendations: list[Recommendation]


class Correction(BaseModel):
    text: str
    confirm: bool = False
    review_first: bool = False


class Choice(BaseModel):
    decision: Decision
    omit: tuple[str, ...] = ()


class Preview(BaseModel):
    fields: dict[str, str]
    draft: str | None


def create_app(root: Path, stop: Callable[[], None] | None = None) -> FastAPI:
    async def follow(monitor: Monitor, closing: asyncio.Event):
        while not closing.is_set():
            try:
                await asyncio.wait_for(closing.wait(), timeout=5)
            except TimeoutError:
                await asyncio.to_thread(monitor.tick)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.service = Service(Repository(root))
        app.state.monitor = Monitor(app.state.service)
        async with command_server(root, app.state.service):
            await asyncio.to_thread(app.state.monitor.tick)
            await asyncio.to_thread(app.state.service.restart)
            closing = asyncio.Event()
            async with asyncio.TaskGroup() as group:
                group.create_task(follow(app.state.monitor, closing))
                try:
                    yield
                finally:
                    closing.set()

    app = FastAPI(title="MeLi Personal", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ORIGINS,
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def local_intent(request: Request, call_next):
        # CORS alone does not block simple cross-origin POST requests.
        if request.method in ("POST", "PUT") and request.headers.get("origin") not in [
            None,
            *ORIGINS,
        ]:
            return JSONResponse({"detail": "Local desktop only"}, status_code=403)
        return await call_next(request)

    @app.exception_handler(KeyError)
    async def missing(_: Request, err: KeyError):
        return JSONResponse({"detail": "Unknown task or run"}, status_code=404)

    @app.exception_handler(ValueError)
    async def conflict(_: Request, err: ValueError):
        return JSONResponse({"detail": str(err)}, status_code=409)

    @app.get("/health")
    def health() -> str:
        return "personal"

    @app.post("/desktop/exit")
    def detach() -> bool:
        if stop and not app.state.service.store.read().background:
            stop()
            return True
        return False

    @app.put("/background")
    def background(enabled: bool) -> bool:
        return app.state.monitor.enable(enabled)

    @app.put("/tasks/{key}/source")
    def source(key: str, body: Source) -> Commitment:
        app.state.monitor.configure(key, body)
        return detail(key)

    @app.post("/tasks/{key}/refresh")
    def refresh(key: str) -> Commitment:
        app.state.monitor.tick(manual=key)
        return detail(key)

    @app.get("/tasks")
    def board(minutes: int = Query(default=30, gt=0)) -> Board:
        service = app.state.service
        desk = service.store.read()
        return Board(
            instance=os.getpid(),
            background=desk.background,
            tasks=desk.tasks,
            recommendations=agenda(desk, service.clock(), minutes),
        )

    @app.get("/tasks/{key}")
    def detail(key: str) -> Commitment:
        return app.state.service.store.read().tasks[key]

    @app.post("/tasks", status_code=201)
    def create(body: NewTask) -> Commitment:
        return app.state.service.create(body)

    @app.put("/tasks/{key}/goal")
    def goal(key: str, body: Goal) -> Commitment:
        app.state.service.revise_goal(key, body)
        return detail(key)

    @app.post("/tasks/{key}/state")
    def state(key: str, state: Literal["active", "paused", "withdrawn", "fulfilled"]) -> Commitment:
        app.state.service.state(key, state)
        return detail(key)

    @app.post("/tasks/{key}/events")
    def observe(key: str, body: Observation) -> bool:
        return app.state.service.observe(key, body)

    @app.get("/tasks/{key}/materials")
    def materials(key: str, audience: Audience) -> Preview:
        task = detail(key)
        return Preview(
            fields=project(task, audience), draft=draft(task) if audience == "public" else None
        )

    @app.put("/tasks/{key}/correction")
    def correct(key: str, body: Correction) -> Experience:
        return app.state.service.correct(key, body.text, body.confirm, body.review_first)

    @app.post("/tasks/{key}/resolve")
    def resolve(key: str, pair: str) -> Commitment:
        app.state.service.resolve(key, pair)
        return detail(key)

    @app.put("/tasks/{key}/snapshot")
    def snapshot(key: str, files: dict[str, str]) -> str:
        return app.state.service.attach(key, files)

    @app.post("/tasks/{key}/runs")
    def propose(key: str, purpose: Literal["implement", "review", "verify"]) -> Run:
        return app.state.service.propose(key, purpose)

    @app.post("/tasks/{key}/runs/{run}/decision")
    def decide(key: str, run: str, body: Choice) -> Commitment:
        app.state.service.decide(key, run, body.decision, body.omit)
        return detail(key)

    @app.get("/tasks/{key}/history")
    def history(key: str) -> list[Entry]:
        return [entry for entry in app.state.service.store.history() if entry.task == key]

    return app
