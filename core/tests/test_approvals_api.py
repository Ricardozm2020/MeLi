def _add(client, content, sensitivity):
    return client.post("/v1/memories", json={"content": content, "sensitivity": sensitivity}).json()


def test_delegation_without_sensitive_context_needs_no_approval(client):
    _add(client, "Prefers FastAPI for APIs", 1)
    plan = client.post(
        "/v1/delegations/prepare",
        json={
            "task": "build an API with FastAPI",
            "recipient": {"name": "codex", "trust_ceiling": 1},
        },
    ).json()
    assert plan["approval"] is None
    assert len(plan["package"]["shared"]) == 1


def test_approval_flow_partial(client):
    _add(client, "Backend stack is FastAPI", 1)
    s1 = _add(client, "Backend deploy budget is 50 USD a month", 2)
    s2 = _add(client, "Backend outage last week was my fault", 2)
    _add(client, "Backend admin password: hunter2!x", 3)

    plan = client.post(
        "/v1/delegations/prepare",
        json={
            "task": "review backend costs",
            "recipient": {"name": "claude-code", "trust_ceiling": 1},
        },
    ).json()
    approval = plan["approval"]
    assert approval["status"] == "pending"
    assert set(approval["pending_ids"]) == {s1["id"], s2["id"]}
    assert [a["id"] for a in client.get("/v1/approvals?status=pending").json()] == [approval["id"]]

    result = client.post(
        f"/v1/approvals/{approval['id']}/decision", json={"approve": [s1["id"]]}
    ).json()
    assert result["approval"]["status"] == "partial"
    shared = {i["id"] for i in result["package"]["shared"]}
    withheld = {i["id"] for i in result["package"]["withheld"]}
    assert s1["id"] in shared and s2["id"] in withheld
    assert not result["package"]["pending_approval"]

    again = client.post(f"/v1/approvals/{approval['id']}/decision", json={"approve": []})
    assert again.status_code == 409
    assert client.get("/v1/approvals?status=pending").json() == []
    assert client.get("/v1/audit/verify").json() == {"entries": 2, "intact": True}


def test_unknown_approval_is_404(client):
    assert client.post("/v1/approvals/nope/decision", json={}).status_code == 404


def test_pending_approval_carries_its_package(client):
    _add(client, "Backend hosting budget is 50 USD a month, mail me@example.com", 2)
    plan = client.post(
        "/v1/delegations/prepare",
        json={"task": "backend hosting", "recipient": {"name": "codex"}},
    ).json()
    got = client.get(f"/v1/approvals/{plan['approval']['id']}").json()
    assert got["package"]["pending_approval"][0]["content"].startswith("Backend hosting")
    decided = client.post(
        f"/v1/approvals/{got['id']}/decision", json={"approve": got["pending_ids"]}
    ).json()
    shared = decided["package"]["shared"][0]["content"]
    assert "example.com" not in shared  # redacted once approved
    assert client.get(f"/v1/approvals/{got['id']}").json()["status"] == "approved"
    assert client.get("/v1/approvals/nope").status_code == 404
