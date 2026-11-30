"""Matrix transport tests.

Unit tests use a mocked HTTP layer. Integration tests need a real homeserver
with open registration: set MELI_MATRIX_URL (CI starts a local Synapse).
"""

import asyncio
import os
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from meli.app import create_app
from meli.config import Settings
from meli.messaging import MatrixClient, MatrixError, MatrixTransport, Message
from meli.messaging.matrix import AGENT_FLAG, event_to_message

URL = os.environ.get("MELI_MATRIX_URL")
needs_server = pytest.mark.skipif(not URL, reason="set MELI_MATRIX_URL to run")


def test_event_to_message_maps_fields_and_skips_non_messages():
    event = {
        "type": "m.room.message",
        "event_id": "$e",
        "sender": "@a:hs",
        "origin_server_ts": 1_700_000_000_000,
        "content": {"msgtype": "m.text", "body": "hi", "m.mentions": {"user_ids": ["@b:hs"]}},
    }
    m = event_to_message("!r:hs", event)
    assert (m.id, m.sender_id, m.body, m.mentions) == ("$e", "@a:hs", "hi", ["@b:hs"])
    assert event_to_message("!r:hs", {"type": "m.room.member", "content": {}}) is None


async def test_errors_carry_matrix_errcode():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"errcode": "M_FORBIDDEN", "error": "nope"})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = MatrixClient("https://hs.example", "token", "@me:hs", http)
    with pytest.raises(MatrixError) as err:
        await client.send_text("!r:hs", "x")
    assert err.value.errcode == "M_FORBIDDEN"


async def test_agent_messages_are_flagged():
    sent = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent.update(httpx.Response(200, content=request.content).json())
        return httpx.Response(200, json={"event_id": "$1"})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    t = MatrixTransport(MatrixClient("https://hs", "t", "@bot:hs", http), as_agent=True)
    await t.send(Message(room_id="!r:hs", sender_id="@bot:hs", body="done"))
    assert sent[AGENT_FLAG] is True and sent["body"] == "done"


async def _users():
    suffix = uuid4().hex[:8]
    me = await MatrixClient.register(URL, f"me{suffix}", "pw-for-tests-1")
    bot = await MatrixClient.register(URL, f"meli{suffix}", "pw-for-tests-1")
    return me, bot


@needs_server
async def test_humans_and_agents_talk_in_one_room():
    me, bot = await _users()
    room = await me.create_room("MeLi dev", invite=[bot.user_id])
    await bot.join(room)

    human, agent = MatrixTransport(me), MatrixTransport(bot, as_agent=True)
    listener = agent.subscribe(room)
    first = asyncio.ensure_future(anext(listener))
    await asyncio.sleep(0.5)

    await human.send(
        Message(room_id=room, sender_id=me.user_id, body="@MeLi summarize", mentions=[bot.user_id])
    )
    received = await asyncio.wait_for(first, 30)
    assert received.body == "@MeLi summarize" and received.mentions == [bot.user_id]

    await agent.send(Message(room_id=room, sender_id=bot.user_id, body="Here is the summary"))
    history = await human.history(room)
    assert [(m.sender_id, m.body) for m in history][-2:] == [
        (me.user_id, "@MeLi summarize"),
        (bot.user_id, "Here is the summary"),
    ]
    raw = await me.messages(room)
    assert raw[-1]["content"][AGENT_FLAG] is True
    await listener.aclose()


@needs_server
async def test_api_uses_matrix_when_configured(tmp_path):
    me, _ = await _users()
    settings = Settings(
        data_dir=tmp_path,
        matrix_homeserver=URL,
        matrix_user=me.user_id,
        matrix_access_token=me.access_token,
    )
    # One event loop for all requests, as under uvicorn.
    with TestClient(create_app(settings)) as client:
        room = client.post("/v1/rooms", json={"name": "api room"}).json()["room_id"]
        assert room.startswith("!")
        msg = {"room_id": room, "sender_id": me.user_id, "body": "from the API"}
        assert client.post(f"/v1/rooms/{room}/messages", json=msg).status_code == 201
        assert client.get(f"/v1/rooms/{room}/messages").json()[-1]["body"] == "from the API"
