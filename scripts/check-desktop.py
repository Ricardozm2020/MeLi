"""Exercise the production webview bundle with a disposable local core and installed Chrome."""

import os
import subprocess
import sys
import time
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

DIST = Path(__file__).resolve().parents[1] / "apps" / "desktop" / "dist"


@contextmanager
def core(root):
    proc = subprocess.Popen([sys.executable, "-m", "meli", "--root", root])
    try:
        for _ in range(100):
            if proc.poll() is not None:
                raise RuntimeError("core exited during startup")
            try:
                with urlopen("http://127.0.0.1:8766/health", timeout=1) as response:
                    assert response.read() == b'"personal"'
                break
            except URLError:
                time.sleep(0.1)
        else:
            raise TimeoutError("core startup timed out")
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def exercise(browser, root):
    page = browser.new_page(locale="en-US", viewport={"width": 1000, "height": 700})
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def check_toggle(label, pressed):
        button = page.get_by_role("button", name=label, exact=True)
        expect(button).to_have_attribute("aria-pressed", str(pressed).lower())
        page.mouse.move(0, 0)
        ratio = button.evaluate(r"""el => {
            const luminance = rgb => {
                const [r,g,b] = rgb.match(/\d+/g).map(n=>Number(n)/255)
                    .map(c => c<=0.04045 ? c/12.92 : ((c+0.055)/1.055)**2.4);
                return 0.2126*r+0.7152*g+0.0722*b;
            };
            const style=getComputedStyle(el);
            const a=luminance(style.color), b=luminance(style.backgroundColor);
            return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
        }""")
        assert ratio >= 4.5, (label, ratio)
        button.click()

    with core(root):
        page.goto("http://localhost:1420")
        check_toggle("Background off · Start", False)
        expect(page.get_by_role("button", name="Background on · Stop")).to_be_enabled()
        click("＋ New commitment")
        for field, value in {
            "title": "Review the schedule",
            "objective": "Reschedule once",
            "acceptance": "Only one alert",
            "revision": "B",
            "private": "personal-only",
        }.items():
            page.locator(f'input[name="{field}"]').fill(value)
        click("Save")
        click("Edit goal")
        page.locator('input[name="priority"]').fill("7")
        click("Save")
        expect(page.locator(".meta")).to_contain_text("Priority 7")
        click("Pause")
        click("Resume")
        click("Independent review")
        expect(page.locator(".approval")).to_contain_text("Only one alert")
        expect(page.locator(".approval")).not_to_contain_text("personal-only")
    page.reload()
    expect(page.locator("footer")).to_have_text("Core offline")
    with core(root):
        page.reload()
        click("中文")
        check_toggle("后台跟进已开 · 关闭", True)
        expect(page.get_by_role("button", name="后台跟进已关 · 开启")).to_be_enabled()
        click("批准并继续")
        expect(page.locator("article")).to_contain_text("已有回执")
        expect(page.locator("article")).to_contain_text("simulation: review B")
        if "MELI_SCREENSHOT" in os.environ:
            page.screenshot(path=os.environ["MELI_SCREENSHOT"], full_page=True)
        page.set_viewport_size({"width": 375, "height": 812})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        click("撤回")
        expect(page.locator("article .status")).to_have_text("已撤回")
        assert page.locator(".approval").count() == 0
    assert not errors, errors


def fresh(browser, home, withdraw):
    """A new home, an installed wheel, a live browser, and two separate core processes."""
    import json

    from meli.personal.domain import Goal
    from meli.personal.monitor import Monitor, Source
    from meli.personal.repository import Repository
    from meli.personal.sandbox import fingerprint
    from meli.personal.service import NewTask, Service

    env = {"HOME": str(home), "PATH": os.environ["PATH"]}

    def cli(*args):
        return json.loads(
            subprocess.check_output([sys.executable, "-I", "-m", "meli.personal", *args], env=env)
        )

    home.mkdir()
    root = home / ".meli-personal"
    old = home / ".meli"
    if withdraw:
        old.mkdir()
        (old / "meli.db").write_bytes(b"old application database")
        (old / "data.key").write_bytes(b"example old key")

    def legacy():
        return {f.name: (f.read_bytes(), f.stat().st_mtime_ns) for f in old.glob("*")}

    before = legacy()
    assert not root.exists()
    assert not cli("list")["tasks"]
    assert (root / "personal.sqlite3").is_file()
    service = Service(Repository(root))
    code = service.create(
        NewTask(
            goal=Goal(title="Open source", priority=2),
            objective="Check the rescheduled reminder",
            acceptance="Once at the new time",
            prior="prior-opinion",
            private="owner-only",
        )
    )
    interview = service.create(
        NewTask(
            goal=Goal(title="Interview", priority=1),
            objective="Prepare two examples",
            acceptance="Two stories",
            private="job-search-notes",
        )
    )
    assert cli("agenda")[0]["task_id"] == code.id
    files = {
        "alarm.py": "def due(now):\n    return now == 2\n",
        "test_alarm.py": """import unittest
from alarm import due
class Alarm(unittest.TestCase):
    def test_rescheduled(self):
        self.assertEqual([t for t in [1,2] if due(t)],[2])
""",
    }
    a = service.attach(code.id, files)
    verify = service.propose(code.id, "verify")
    service.decide(code.id, verify.id, "approve")
    assert cli("show", code.id)["evidence"][-1]["verified"]
    inbox = home / "incoming"
    inbox.mkdir()
    monitor = Monitor(service)
    monitor.configure(code.id, Source(directory=str(inbox)))
    monitor.enable(True)
    page = browser.new_page(locale="en-US")
    page.set_default_timeout(10000)

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    with core(root):
        page.goto("http://localhost:1420")
        expect(page.locator("article h1")).to_have_text("Open source")
        page.close()

    # While away, the same review arrives twice and the interview moves up.
    def event(name, kind, value, at):
        return json.dumps(dict(source="fixture", key=name, kind=kind, at=at, value=value))

    for copy in (1, 2):
        (inbox / f"review{copy}.json").write_text(event("r", "review", "Please recheck", 2))
    files["alarm.py"] = "def due(now):\n    return now in (2,)\n"
    b = fingerprint(files)
    assert a != b
    (inbox / "push.json").write_text(event("push", "revision", b, 3))
    cli("observe", interview.id, event("earlier", "deadline", str(int(time.time()) + 900), 4))
    with core(root):
        page = browser.new_page(locale="en-US")
        page.goto("http://localhost:1420")
        expect(page.locator("article h1")).to_have_text("Interview")
        page.locator("nav button").filter(has_text="Open source").click()
        expect(page.locator("article")).to_contain_text("Evidence expired")
        assert sum(e["kind"] == "review" for e in cli("show", code.id)["observations"]) == 1
        page.locator('input[type="file"]').set_input_files(
            [
                {"name": name, "mimeType": "text/plain", "buffer": value.encode()}
                for name, value in files.items()
            ]
        )
        expect(page.get_by_role("button", name="Verify", exact=True)).to_be_visible()
        click("Independent review")
        approval = page.locator(".approval")
        expect(approval).to_contain_text("python-review")
        expect(approval).to_contain_text("Once at the new time")
        for forbidden in ["prior-opinion", "job-search-notes", "owner-only"]:
            expect(approval).not_to_contain_text(forbidden)
        review = cli("show", code.id)["runs"][-1]
        if withdraw:
            (inbox / "withdraw.json").write_text(event("stop", "withdraw", "No longer needed", 5))
            click("Check now")
            expect(page.locator("article .status")).to_have_text("Withdrawn")
            expect(approval).to_have_count(0)
        else:
            click("Approve and continue")
            expect(page.locator("article")).to_contain_text("analyzed")
            click("Verify")
            expect(approval).to_contain_text("macos-unittest")
            click("Approve and continue")
            expect(page.locator("article .status")).to_have_text("Verified")
            click("Preview public draft")
        task = cli("show", code.id)
        events = [e for e in cli("history") if e["task"] == code.id]
        trace = [e["event"] for e in events if e["run"] == review["id"]]
        expect(page.locator("article")).to_contain_text(review["id"])
        assert task["revision"] == b and task["evidence"][0]["revision"] == a
        assert task["runs"][1]["status"] == ("cancelled" if withdraw else "returned")
        assert trace == (["preview"] if withdraw else ["preview", "approve", "started", "returned"])
        public = cli("materials", code.id, "public")
        if withdraw:
            assert public == {"draft": None} and [e["event"] for e in events].count("started") == 1
        else:
            assert task["evidence"][-1]["verified"] and task["evidence"][-1]["revision"] == b
            assert "test_rescheduled" in task["runs"][-1]["artifact"]["output"]
            assert public["draft"] and b in public["draft"] and a not in public["draft"]
            assert not any(
                v in str(public) for v in ["prior-opinion", "job-search-notes", "owner-only"]
            )
            expect(page.locator("article")).to_contain_text(public["draft"])
        assert cli("show", interview.id)["state"] == "active"
        page.close()
    assert legacy() == before
    print(
        "Fresh install",
        "withdrawn" if withdraw else "verified draft",
        code.id,
        trace,
        "legacy unchanged",
    )


if __name__ == "__main__":
    with (
        TemporaryDirectory() as directory,
        sync_playwright() as api,
        ThreadingHTTPServer(
            ("127.0.0.1", 1420), partial(SimpleHTTPRequestHandler, directory=str(DIST))
        ) as server,
    ):
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = api.chromium.launch(channel="chrome")
            if "--fresh" in sys.argv:
                for withdraw in (False, True):
                    fresh(browser, Path(directory) / str(withdraw), withdraw)
            else:
                exercise(browser, directory)
            browser.close()
        finally:
            server.shutdown()
    print("Desktop lifecycle passed")
