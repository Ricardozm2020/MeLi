import json
import subprocess
import sys

from fastapi.testclient import TestClient

from meli.app import create_app


def test_task_lifecycle_crosses_cli_and_http(tmp_path):
    def cli(*args):
        return json.loads(
            subprocess.check_output(
                [sys.executable, "-m", "meli.personal", "--root", str(tmp_path), *args]
            )
        )

    item = cli("create", "work", "case", "proof")
    key = item["id"]
    url = f"/tasks/{key}"
    with TestClient(create_app(tmp_path)) as client:
        assert client.get(url).json() == item
        assert client.get("/v1/memories").status_code == 404
        assert client.get("/tasks/missing").status_code == 404
        assert (
            client.put(url + "/goal", json={"title": "focus", "priority": 8}).json()["goal"][
                "priority"
            ]
            == 8
        )
        assert client.get("/tasks").json()["recommendations"] == cli("agenda")
        event = {"source": "me", "kind": "revision", "value": "C", "at": 12, "key": "v"}
        assert client.post(url + "/events", json=event).json() is True
        assert client.post(url + "/events", json=event).json() is False
        preview = client.post(url + "/runs?purpose=review").json()
        assert preview["status"] == "pending"
    with TestClient(create_app(tmp_path)) as client:
        decision = f"{url}/runs/{preview['id']}/decision"
        task = client.post(decision, json={"decision": "approve"}).json()
        assert task == cli("show", key)
        assert task["runs"][0]["receipt"] == "simulation: review C"
        assert client.post(decision, json={"decision": "approve"}).status_code == 409
        events = client.get(url + "/history").json()
        assert events == cli("history")
        assert [e["event"] for e in events] == [
            "created",
            "goal",
            "revision",
            "preview",
            "approve",
            "started",
            "returned",
        ]
        assert client.post(url + "/state?state=withdrawn").json()["state"] == "withdrawn"
        assert client.get(url + "/materials?audience=public").json() == {
            "fields": {},
            "draft": None,
        }


def test_only_confirmed_fields_reach_executor(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        created = client.post(
            "/tasks",
            json={
                "goal": {"title": "work"},
                "objective": "task",
                "acceptance": "done",
                "private": "do not share",
                "prior": "declined",
            },
        )
        assert created.status_code == 201
        url = "/tasks/" + created.json()["id"]
        item = client.post(url + "/runs?purpose=implement").json()
        result = client.post(
            url + "/runs/" + item["id"] + "/decision",
            json={"decision": "partial", "omit": ["prior"]},
        ).json()
        fields = result["runs"][0]["proposal"]["content"]
        assert fields == {"objective": "task", "acceptance": "done", "revision": ""}
        assert client.post(url + "/state?state=paused").json()["state"] == "paused"
        assert client.post(url + "/runs?purpose=review").status_code == 409
        assert client.post(url + "/state?state=active").json()["state"] == "active"


def test_live_cli_is_handled_by_the_owner_process(tmp_path, monkeypatch):
    import os

    from meli.personal.service import Service

    original = Service.create
    writers = []

    def record(self, request):
        writers.append(os.getpid())
        return original(self, request)

    monkeypatch.setattr(Service, "create", record)
    cmd = [sys.executable, "-m", "meli.personal", "--root", str(tmp_path)]
    (tmp_path / "command.sock").symlink_to("/tmp/meli-missing-target/cli")
    assert not json.loads(subprocess.check_output([*cmd, "list"]))["tasks"]
    with TestClient(create_app(tmp_path)) as client:
        created = json.loads(
            subprocess.check_output([*cmd, "create", "owner", "object", "criteria"])
        )
        assert writers == [client.get("/tasks").json()["instance"]]
        assert client.get("/tasks/" + created["id"]).json() == created
        recovery = subprocess.run([*cmd, "recover"], capture_output=True, text=True)
        assert recovery.returncode != 0 and "owned by the running core" in recovery.stderr
    assert not (tmp_path / "command.sock").is_symlink()
    assert json.loads(subprocess.check_output([*cmd, "show", created["id"]])) == created
