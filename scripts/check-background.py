"""Launch the actual Rust desktop lifecycle adapter and an isolated Python core."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import Request, urlopen

TAURI = Path(__file__).resolve().parents[1] / "apps/desktop/src-tauri"


def api(path="/tasks", method="GET", body=None):
    request = Request(
        "http://127.0.0.1:8766" + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-type": "application/json"},
    )
    with urlopen(request, timeout=2) as response:
        return json.load(response)


def wait_for(predicate):
    for _ in range(150):
        try:
            board = api()
        except URLError:
            board = None
        if predicate(board):
            return board
        time.sleep(0.1)
    raise TimeoutError("Desktop lifecycle transition did not occur")


with TemporaryDirectory() as directory:
    root = Path(directory)
    source = root / "window.rs"
    source.write_text(
        'mod core {include!("adapter.rs");}\n'
        "fn main(){if std::env::args().len()==1{core::ensure_core().unwrap()}"
        "else{core::detach().unwrap()}}"
    )
    (root / "adapter.rs").write_text((TAURI / "src/core.rs").read_text().replace("//!", "//", 1))
    window = root / "window"
    env = dict(
        os.environ,
        CARGO_MANIFEST_DIR=str(TAURI),
        MELI_PERSONAL_CORE_CMD=f"{sys.executable} -m meli --root {root}/personal",
    )
    subprocess.run(["rustc", "--edition=2021", source, "-o", window], env=env, check=True)

    def invoke(*args):
        subprocess.run([window, *args], env=env, check=True)

    try:
        api()
    except URLError:
        pass
    else:
        raise RuntimeError("Port 8766 in use")
    invoke()
    first = wait_for(lambda b: b is not None)
    command_link = root / "personal" / "command.sock"
    try:
        assert not first["tasks"] and not first["background"]
        assert command_link.is_symlink()
        endpoint = command_link.readlink()
        assert endpoint.is_socket()
        key = api(
            "/tasks",
            "POST",
            {"goal": {"title": "project"}, "objective": "fix", "acceptance": "one"},
        )["id"]
        path = f"/tasks/{key}"
        api(path + "/source", "PUT", {"directory": directory})
        api("/background?enabled=true", "PUT")
        invoke("exit")
        (root / "new.json").write_text(
            json.dumps(dict(source="fixture", key="1", at=3, kind="revision", value="B"))
        )
        wait_for(lambda b: b and b["tasks"][key]["revision"] == "B")
        invoke()
        assert api()["instance"] == first["instance"]
        assert len(api(path)["observations"]) == 1
    finally:
        api("/background?enabled=false", "PUT")
        invoke("exit")
    # Uvicorn closes the HTTP port before the lifespan handler releases the CLI socket.
    wait_for(lambda b: b is None and not command_link.is_symlink() and not endpoint.exists())
    print("Background detach, ingest, reconnect and shutdown passed")
