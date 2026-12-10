"""A minimal Agent Client Protocol (ACP) client.

ACP is JSON-RPC 2.0 over the agent's stdio, one JSON message per line. MeLi is
the *client*: it starts the agent (for example the Claude Code or Codex ACP
adapters), opens a session in a working directory, sends one prompt, and
answers the agent's requests:

- ``session/request_permission``: decided by MeLi's policy, rejected by default
- ``fs/read_text_file`` / ``fs/write_text_file``: only inside the session's
  working directory
- anything else: "method not found"

Only the context the gateway released is put in the prompt. Note that agents
which run their own tools locally can still read files on their own; the
working directory is the boundary MeLi controls.
"""

import asyncio
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from meli.context.broker import Recipient
from meli.context.sensitivity import ContextItem, Sensitivity

PROTOCOL_VERSION = 1

# (tool_call, options) -> chosen optionId, or None to cancel
PermissionPolicy = Callable[[dict[str, Any], list[dict[str, Any]]], str | None]


def reject_all(tool_call: dict[str, Any], options: list[dict[str, Any]]) -> str | None:
    """Default policy: pick a reject option if offered, otherwise cancel."""
    for opt in options:
        if opt.get("kind") in ("reject_once", "reject_always"):
            return opt["optionId"]
    return None


class AcpEvent(BaseModel):
    """Something the agent asked for during a run, kept for the audit trail."""

    kind: str  # permission | fs_read | fs_write
    detail: str
    allowed: bool


class AcpError(RuntimeError):
    pass


def render_prompt(task: str, context: list[ContextItem]) -> str:
    if not context:
        return task
    lines = [
        task,
        "",
        "Context from the user's personal agent (MeLi). It was selected for this task;",
        "do not ask for more personal information.",
    ]
    for item in context:
        lines.append(f"- ({Sensitivity(item.sensitivity).name.lower()}) {item.content}")
    return "\n".join(lines)


class AcpAgent:
    """An external agent reached over ACP. Implements ``ExternalAgent``."""

    def __init__(
        self,
        command: list[str],
        recipient: Recipient,
        cwd: Path,
        permission_policy: PermissionPolicy = reject_all,
        timeout: float = 600.0,
        env: dict[str, str] | None = None,
    ) -> None:
        self.command = command
        self.recipient = recipient
        self.cwd = cwd.resolve()
        self.permission_policy = permission_policy
        self.timeout = timeout
        self.env = env
        self.events: list[AcpEvent] = []

    async def run(self, task: str, context: list[ContextItem]) -> str:
        return await asyncio.wait_for(self._run(render_prompt(task, context)), self.timeout)

    # --- JSON-RPC plumbing ---

    async def _run(self, prompt: str) -> str:
        proc = await asyncio.create_subprocess_exec(
            *self.command,
            cwd=self.cwd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={**os.environ, **(self.env or {})},
            limit=16 * 1024 * 1024,
        )
        assert proc.stdin and proc.stdout
        self._proc = proc
        self._next_id = 0
        self._waiting: dict[int, asyncio.Future[Any]] = {}
        self._text: list[str] = []
        reader = asyncio.create_task(self._read_loop(proc.stdout))
        try:
            await self._call(
                "initialize",
                {
                    "protocolVersion": PROTOCOL_VERSION,
                    "clientCapabilities": {
                        "fs": {"readTextFile": True, "writeTextFile": True},
                        "terminal": False,
                    },
                    "clientInfo": {"name": "meli", "version": "0.0.1"},
                },
            )
            session = await self._call("session/new", {"cwd": str(self.cwd), "mcpServers": []})
            result = await self._call(
                "session/prompt",
                {"sessionId": session["sessionId"], "prompt": [{"type": "text", "text": prompt}]},
            )
            if result.get("stopReason") not in ("end_turn", None):
                self._text.append(f"\n[stopped: {result['stopReason']}]")
            return "".join(self._text)
        finally:
            reader.cancel()
            if proc.returncode is None:
                proc.terminate()
                try:
                    await asyncio.wait_for(proc.wait(), 5)
                except TimeoutError:
                    proc.kill()

    async def _send(self, message: dict[str, Any]) -> None:
        assert self._proc.stdin
        self._proc.stdin.write((json.dumps({"jsonrpc": "2.0", **message}) + "\n").encode())
        await self._proc.stdin.drain()

    async def _call(self, method: str, params: dict[str, Any]) -> Any:
        self._next_id += 1
        fut: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
        self._waiting[self._next_id] = fut
        await self._send({"id": self._next_id, "method": method, "params": params})
        return await fut

    async def _read_loop(self, stdout: asyncio.StreamReader) -> None:
        err: Exception | None = None
        cancelled = False
        try:
            while line := await stdout.readline():
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue  # agents sometimes log to stdout; ignore non-JSON lines
                if not isinstance(msg, dict):
                    continue
                if "method" in msg:
                    await self._on_agent_message(msg)
                elif msg.get("id") in self._waiting:
                    fut = self._waiting.pop(msg["id"])
                    if "error" in msg:
                        fut.set_exception(AcpError(msg["error"].get("message", "agent error")))
                    else:
                        fut.set_result(msg.get("result"))
        except asyncio.CancelledError:
            cancelled = True
            raise
        except Exception as e:
            err = e
        finally:
            if not cancelled:
                reason = f"read loop failed: {err}" if err is not None else "agent exited"
                for fut in self._waiting.values():
                    if not fut.done():
                        fut.set_exception(AcpError(reason))

    async def _on_agent_message(self, msg: dict[str, Any]) -> None:
        method, params = msg["method"], msg.get("params") or {}
        if method == "session/update":
            update = params.get("update", {})
            if update.get("sessionUpdate") == "agent_message_chunk":
                content = update.get("content", {})
                if content.get("type") == "text":
                    self._text.append(content.get("text", ""))
            return
        if "id" not in msg:
            return  # other notifications are informational
        try:
            result = self._handle_request(method, params)
        except _RpcError as e:
            await self._send({"id": msg["id"], "error": {"code": e.code, "message": str(e)}})
            return
        await self._send({"id": msg["id"], "result": result})

    def _inside_cwd(self, path: str) -> Path:
        try:
            p = Path(path)
            p = (self.cwd / p if not p.is_absolute() else p).resolve()
        except (OSError, ValueError) as e:
            raise _RpcError(-32602, f"invalid path: {e}") from e
        if not p.is_relative_to(self.cwd):
            raise _RpcError(-32602, "path is outside the session directory")
        return p

    def _handle_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method == "session/request_permission":
            tool = params.get("toolCall", {})
            choice = self.permission_policy(tool, params.get("options", []))
            kinds = {o["optionId"]: o.get("kind", "") for o in params.get("options", [])}
            allowed = choice is not None and kinds.get(choice, "").startswith("allow")
            self.events.append(
                AcpEvent(kind="permission", detail=str(tool.get("title", "")), allowed=allowed)
            )
            if choice is None:
                return {"outcome": {"outcome": "cancelled"}}
            return {"outcome": {"outcome": "selected", "optionId": choice}}
        if method == "fs/read_text_file":
            raw_path = params.get("path")
            if not isinstance(raw_path, str):
                raise _RpcError(-32602, "missing or invalid path")
            try:
                path = self._inside_cwd(raw_path)
            except _RpcError:
                self.events.append(AcpEvent(kind="fs_read", detail=raw_path, allowed=False))
                raise
            self.events.append(AcpEvent(kind="fs_read", detail=str(path), allowed=True))
            try:
                text = path.read_text(encoding="utf-8")
            except FileNotFoundError as e:
                raise _RpcError(-32002, f"file not found: {raw_path}") from e
            except (OSError, UnicodeDecodeError) as e:
                raise _RpcError(-32603, str(e)) from e
            lines = text.splitlines(keepends=True)
            start = max(0, (params.get("line") or 1) - 1)
            end = start + params["limit"] if params.get("limit") else None
            return {"content": "".join(lines[start:end])}
        if method == "fs/write_text_file":
            raw_path = params.get("path")
            content = params.get("content")
            if not isinstance(raw_path, str) or not isinstance(content, str):
                raise _RpcError(-32602, "missing or invalid path or content")
            try:
                path = self._inside_cwd(raw_path)
            except _RpcError:
                self.events.append(AcpEvent(kind="fs_write", detail=raw_path, allowed=False))
                raise
            self.events.append(AcpEvent(kind="fs_write", detail=str(path), allowed=True))
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            except OSError as e:
                raise _RpcError(-32603, str(e)) from e
            return {}
        raise _RpcError(-32601, f"method not supported: {method}")


class _RpcError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
