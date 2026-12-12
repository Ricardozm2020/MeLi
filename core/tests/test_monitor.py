import json

from fastapi.testclient import TestClient

from meli.app import create_app
from meli.personal.domain import Goal
from meli.personal.monitor import Monitor, Source
from meli.personal.repository import Repository
from meli.personal.service import NewTask, Service


def test_wake_catches_up_once_without_dispatch(tmp_path):
    now = 1
    service = Service(Repository(tmp_path), clock=lambda: now)
    task = service.create(
        NewTask(goal=Goal(title="interview", due=42), objective="case", acceptance="two")
    )
    run = service.propose(task.id, "review")
    folder = tmp_path / "incoming"
    folder.mkdir()
    monitor = Monitor(service)
    monitor.configure(task.id, Source(directory=str(folder)))
    event = {"source": "me", "key": "a", "kind": "review", "at": 2, "value": "response"}
    (folder / "one.json").write_text(json.dumps(event))
    monitor.tick()
    assert not service.store.read().tasks[task.id].observations
    monitor.enable(True)
    now = 1500
    (folder / "bad.json").write_text("malformed")
    (folder / "repeat.json").write_text(json.dumps(event))
    for _ in range(3):
        Monitor(Service(Repository(tmp_path), clock=lambda: now)).tick()
    item = service.store.read().tasks[task.id]
    assert "bad.json" in item.directory_error and len(item.directory_cursor) == 2
    assert len(item.observations) == 1 and item.reminders == ["due 42"]
    assert item.runs[0].id == run.id and item.runs[0].status == "pending"
    assert [x.event for x in service.store.history()][-2:] == ["due", "review"]
    (folder / "withdraw.json").write_text(
        json.dumps({**event, "key": "b", "kind": "withdraw", "at": 3})
    )
    monitor.enable(False)
    monitor.tick()
    assert service.store.read().tasks[task.id].state == "active"
    monitor.tick(manual=task.id)
    assert service.store.read().tasks[task.id].runs[0].status == "cancelled"


def test_desktop_ownership_and_browser_intent(tmp_path):
    stops = []
    with TestClient(create_app(tmp_path, lambda: stops.append(True))) as client:
        assert client.put("/background?enabled=true").json() is True
        assert client.post("/desktop/exit").json() is False and not stops
        assert client.get("/tasks").json()["background"] is True
        assert client.put("/background?enabled=false").json() is False
        assert (
            client.post("/desktop/exit", headers={"origin": "https://example.org"}).status_code
            == 403
        )
        assert client.post("/desktop/exit").json() is True and stops == [True]
    with TestClient(create_app(tmp_path)) as client:
        assert client.post("/desktop/exit").json() is False
        assert client.get("/tasks").json()["background"] is False
