from fastapi.testclient import TestClient

from meli.app import create_app


class FakeRuntime:
    def __init__(self):
        self.prompts = []

    async def ask(self, message, *, session_key="meli:default"):
        self.prompts.append((message, session_key))
        return "Sure: " + message.splitlines()[0]


def _client(settings, runtime):
    return TestClient(create_app(settings, runtime=runtime))


def _say(client, body, mentions=()):
    msg = {"room_id": "r1", "sender_id": "me", "body": body, "mentions": list(mentions)}
    assert client.post("/v1/rooms/r1/messages", json=msg).status_code == 201
    return client.get("/v1/rooms/r1/messages").json()


def test_replies_only_when_mentioned(settings):
    rt = FakeRuntime()
    client = _client(settings, rt)
    assert len(_say(client, "just chatting")) == 1
    history = _say(client, "@MeLi what's my backend stack?")
    assert history[-1]["sender_id"] == "meli"
    assert history[-1]["body"].startswith("Sure: @MeLi")
    assert rt.prompts[0][1] == "room:r1"


def test_uses_relevant_memories_through_the_gateway(settings):
    rt = FakeRuntime()
    client = _client(settings, rt)
    client.post(
        "/v1/memories", json={"content": "Backend stack is FastAPI, mail me@x.io", "sensitivity": 1}
    )
    client.post("/v1/memories", json={"content": "Has a cat called Mochi", "sensitivity": 1})
    _say(client, "remind me of my backend stack", mentions=["meli"])
    prompt = rt.prompts[0][0]
    assert "FastAPI" in prompt and "me@x.io" not in prompt and "Mochi" not in prompt
    assert client.get("/v1/audit").json()[-1]["recipient"] == "model"


def test_sensitive_memories_need_approval_first(settings):
    rt = FakeRuntime()
    client = _client(settings, rt)
    client.post("/v1/memories", json={"content": "Backend salary budget is 9000", "sensitivity": 2})
    history = _say(client, "@MeLi plan the backend budget")
    assert rt.prompts == []
    assert "Approve request" in history[-1]["body"]
    assert len(client.get("/v1/approvals?status=pending").json()) == 1


def test_no_runtime_means_no_reply(settings):
    client = _client(settings, None)
    assert len(_say(client, "@MeLi hello")) == 1
