from fastapi.testclient import TestClient

from meli.app import create_app


def test_memory_preview_and_audit_flow():
    client = TestClient(create_app())
    assert client.get("/health").json()["status"] == "ok"

    m = client.post("/v1/memories", json={"content": "uses FastAPI", "sensitivity": 0}).json()
    client.post("/v1/memories", json={"content": "home address", "sensitivity": 2})

    pkg = client.post(
        "/v1/context/preview",
        json={"task": "write an API", "recipient": {"name": "claude-code", "trust_ceiling": 1}},
    ).json()
    assert [i["id"] for i in pkg["shared"]] == [m["id"]]
    assert len(pkg["pending_approval"]) == 1
    assert client.get("/v1/audit").json()[0]["recipient"] == "claude-code"

    assert client.delete(f"/v1/memories/{m['id']}").status_code == 204
    assert len(client.get("/v1/memories").json()) == 1


def test_messages_from_humans_and_agents_share_a_room():
    client = TestClient(create_app())
    for sender in ("me", "agent:assistant"):
        r = client.post(
            "/v1/rooms/r1/messages", json={"room_id": "r1", "sender_id": sender, "body": "hi"}
        )
        assert r.status_code == 201
    assert [m["sender_id"] for m in client.get("/v1/rooms/r1/messages").json()] == [
        "me",
        "agent:assistant",
    ]
