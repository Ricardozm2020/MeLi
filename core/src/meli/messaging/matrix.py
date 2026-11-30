"""Matrix transport over the Client-Server API.

MeLi participants (people and agents) are ordinary Matrix users, so any Matrix
client can join the same rooms. Messages sent by agents are marked with
``dev.meli.agent`` in their content so clients can label them.

Not done yet: end-to-end encryption (planned via vodozemac in the Rust
layer). Until then, rooms are only as private as the homeserver, which is why
self-hosting is the default recommendation.
"""

import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote
from uuid import uuid4

import httpx

from meli.messaging.models import Message

AGENT_FLAG = "dev.meli.agent"


class MatrixError(RuntimeError):
    def __init__(self, status: int, errcode: str, message: str) -> None:
        super().__init__(f"{status} {errcode}: {message}")
        self.status = status
        self.errcode = errcode


class MatrixClient:
    """The handful of Client-Server API calls MeLi needs."""

    def __init__(
        self,
        homeserver: str,
        access_token: str,
        user_id: str,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        self.homeserver = homeserver.rstrip("/")
        self.access_token = access_token
        self.user_id = user_id
        self._http = http or httpx.AsyncClient(timeout=60)

    @staticmethod
    async def _post_unauthed(
        homeserver: str, path: str, body: dict[str, Any], http: httpx.AsyncClient | None
    ) -> dict[str, Any]:
        client = http or httpx.AsyncClient(timeout=30)
        r = await client.post(f"{homeserver.rstrip('/')}/_matrix/client/v3{path}", json=body)
        data = r.json()
        if r.status_code >= 400:
            raise MatrixError(r.status_code, data.get("errcode", ""), data.get("error", ""))
        return data

    @classmethod
    async def login(
        cls, homeserver: str, user: str, password: str, http: httpx.AsyncClient | None = None
    ) -> "MatrixClient":
        data = await cls._post_unauthed(
            homeserver,
            "/login",
            {
                "type": "m.login.password",
                "identifier": {"type": "m.id.user", "user": user},
                "password": password,
                "initial_device_display_name": "MeLi",
            },
            http,
        )
        return cls(homeserver, data["access_token"], data["user_id"], http)

    @classmethod
    async def register(
        cls, homeserver: str, user: str, password: str, http: httpx.AsyncClient | None = None
    ) -> "MatrixClient":
        """Open registration (development homeservers only)."""
        data = await cls._post_unauthed(
            homeserver,
            "/register",
            {"username": user, "password": password, "auth": {"type": "m.login.dummy"}},
            http,
        )
        return cls(homeserver, data["access_token"], data["user_id"], http)

    async def _req(self, method: str, path: str, **kw: Any) -> dict[str, Any]:
        r = await self._http.request(
            method,
            f"{self.homeserver}/_matrix/client/v3{path}",
            headers={"Authorization": f"Bearer {self.access_token}"},
            **kw,
        )
        data = r.json() if r.content else {}
        if r.status_code >= 400:
            raise MatrixError(r.status_code, data.get("errcode", ""), data.get("error", ""))
        return data

    async def create_room(self, name: str, invite: list[str] | None = None) -> str:
        data = await self._req(
            "POST",
            "/createRoom",
            json={"name": name, "preset": "private_chat", "invite": invite or []},
        )
        return data["room_id"]

    async def join(self, room_id: str) -> None:
        await self._req("POST", f"/join/{quote(room_id)}", json={})

    async def send_text(
        self, room_id: str, body: str, mentions: list[str] | None = None, agent: bool = False
    ) -> str:
        content: dict[str, Any] = {
            "msgtype": "m.text",
            "body": body,
            "m.mentions": {"user_ids": mentions or []},
        }
        if agent:
            content[AGENT_FLAG] = True
        txn = uuid4().hex
        data = await self._req(
            "PUT", f"/rooms/{quote(room_id)}/send/m.room.message/{txn}", json=content
        )
        return data["event_id"]

    async def messages(self, room_id: str, limit: int = 50) -> list[dict[str, Any]]:
        data = await self._req(
            "GET",
            f"/rooms/{quote(room_id)}/messages",
            params={"dir": "b", "limit": limit},
        )
        return list(reversed(data.get("chunk", [])))

    async def sync(self, since: str | None, timeout_ms: int = 30000) -> dict[str, Any]:
        params: dict[str, Any] = {"timeout": timeout_ms}
        if since:
            params["since"] = since
        return await self._req("GET", "/sync", params=params, timeout=timeout_ms / 1000 + 30)


def event_to_message(room_id: str, event: dict[str, Any]) -> Message | None:
    if event.get("type") != "m.room.message":
        return None
    content = event.get("content", {})
    if "body" not in content:
        return None
    return Message(
        id=event["event_id"],
        room_id=room_id,
        sender_id=event["sender"],
        body=content["body"],
        mentions=content.get("m.mentions", {}).get("user_ids", []),
        sent_at=datetime.fromtimestamp(
            event.get("origin_server_ts", time.time() * 1000) / 1000, UTC
        ),
    )


class MatrixTransport:
    """``Transport`` backed by a Matrix homeserver.

    ``Message.room_id`` is the Matrix room id. The sender is always the logged
    in user; ``as_agent`` marks everything this transport sends as coming from
    an agent (use one transport per participant).
    """

    def __init__(self, client: MatrixClient, as_agent: bool = False) -> None:
        self.client = client
        self.as_agent = as_agent

    async def create_room(self, name: str, invite: list[str]) -> str:
        return await self.client.create_room(name, invite)

    async def send(self, message: Message) -> None:
        await self.client.send_text(message.room_id, message.body, message.mentions, self.as_agent)

    async def history(self, room_id: str, limit: int = 50) -> list[Message]:
        events = await self.client.messages(room_id, limit)
        return [m for e in events if (m := event_to_message(room_id, e))]

    async def subscribe(self, room_id: str) -> AsyncIterator[Message]:
        since = (await self.client.sync(None, timeout_ms=0))["next_batch"]
        while True:
            data = await self.client.sync(since)
            since = data["next_batch"]
            room = data.get("rooms", {}).get("join", {}).get(room_id, {})
            for event in room.get("timeline", {}).get("events", []):
                if msg := event_to_message(room_id, event):
                    yield msg
