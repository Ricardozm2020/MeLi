"""Render the bilingual README from local design sources and a temporary personal workspace."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse

from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

from meli.app import create_app

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "docs/design"
DIST = ROOT / "apps/desktop/dist"


def sample(root: Path, zh: bool):
    """Use the normal API to build the board. Never read a developer's workspace."""
    with TestClient(create_app(root)) as client:

        def task(title, objective, acceptance, minutes, priority, **other):
            response = client.post(
                "/tasks",
                json={
                    "goal": dict(title=title, minutes=minutes, priority=priority),
                    "objective": objective,
                    "acceptance": acceptance,
                    **other,
                },
            )
            return response.raise_for_status().json()["id"]

        def local(en, cn):
            return cn if zh else en

        key = task(
            local("Review the reminder fix", "复核改期提醒"),
            local(
                "Check the reminder after a meeting moves from 2 pm to 4 pm.",
                "会议从下午两点改到四点后，检查提醒是否随之更新。",
            ),
            local("No alert at 2 pm. Exactly one alert at 4 pm.", "两点不提醒，四点只提醒一次。"),
            15,
            3,
            private=local("Keep the evening free for interview prep.", "今晚留给面试准备。"),
            prior="Already fixed",
        )
        task(
            local("Prepare interview examples", "准备面试案例"), "Interview", "Two examples", 20, 5
        )
        waiting = task(
            local("Wait for release notes", "等待发布说明"), "Notes", "Check reply", 10, 1
        )
        client.post(
            f"/tasks/{waiting}/events",
            json=dict(source="example", key="1", at=42, kind="waiting", value="maintainer"),
        ).raise_for_status()
        client.put(
            f"/tasks/{key}/snapshot",
            json={
                "reminder.py": "def due(hour):\n    return hour == 16\n",
                "test_reminder.py": "import unittest\nfrom reminder import due\n\n"
                "class Reminder(unittest.TestCase):\n    def test_moves(self):\n"
                "        self.assertEqual([t for t in [14,16] if due(t)], [16])\n",
            },
        ).raise_for_status()
        client.post(f"/tasks/{key}/runs?purpose=review").raise_for_status()
        board = client.get("/tasks").raise_for_status().json()
        assert board["recommendations"][0]["task_id"] != key
        return board


def render(browser, output: Path, locale: str, theme: str, board, scale: float):
    page = browser.new_page(
        locale=locale, viewport={"width": 1200, "height": 1000}, device_scale_factor=scale
    )
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))

    def serve(route):
        url = urlparse(route.request.url)
        if url.netloc == "127.0.0.1:8766" and url.path == "/tasks":
            route.fulfill(
                json=board, headers={"access-control-allow-origin": "http://localhost:1420"}
            )
        elif url.netloc == "localhost:1420":
            route.fulfill(path=DIST / (url.path.lstrip("/") or "index.html"))
        else:
            route.abort()

    page.route("http://**/*", serve)
    page.route("https://**/*", lambda route: route.abort())
    zh = locale == "zh-CN"
    for name in ("banner", "architecture", "context-gateway", "app"):
        page.goto((DESIGN / f"{name}.html").as_uri() + f"?lang={locale}&theme={theme}")
        if name == "app":
            page.locator("iframe").evaluate('frame => frame.src = "http://localhost:1420/"')
            panel = page.frame_locator("iframe")
            panel.locator("nav button").filter(
                has_text="复核改期提醒" if zh else "Review the reminder fix"
            ).click()
            approval = panel.locator(".approval")
            expect(approval).to_contain_text("python-review")
            expect(approval).not_to_contain_text("Already fixed")
            expect(approval).not_to_contain_text("今晚留给" if zh else "Keep the evening")
            expect(approval.get_by_role("button").first).to_be_in_viewport(ratio=1)
        page.evaluate("document.fonts.ready")
        assert not errors, errors
        assert page.evaluate("document.body.scrollWidth <= 1200"), name
        path = output / f"{name}-{theme}{'.zh-CN' if zh else ''}.png"
        page.locator("body").screenshot(path=path)
        print(path.name)
    page.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "docs/images")
    parser.add_argument("--scale", type=float, default=2)
    args = parser.parse_args()
    with TemporaryDirectory() as folder, sync_playwright() as api:
        browser = api.chromium.launch(channel="chrome")
        for locale in ("en-US", "zh-CN"):
            board = sample(Path(folder) / locale, locale == "zh-CN")
            for theme in ("light", "dark"):
                render(browser, args.output, locale, theme, board, args.scale)
        browser.close()


if __name__ == "__main__":
    main()
