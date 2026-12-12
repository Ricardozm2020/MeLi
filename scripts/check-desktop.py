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

    with core(root):
        page.goto("http://localhost:1420")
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
            exercise(browser, directory)
            browser.close()
        finally:
            server.shutdown()
    print("Desktop lifecycle passed")
