# Contributing

[简体中文](docs/zh-CN/CONTRIBUTING.md)

MeLi is at an early stage. Opening an issue to discuss an idea is the best place to start.

- Before submitting, run `cd core && uv run ruff check . && uv run ruff format --check . && uv run pytest`
- For the desktop app, run `cd apps/desktop && pnpm build`
- Keep each pull request to one change, and explain the motivation and how you verified it
- Changes to the privacy policy code (`core/src/meli/context/`) must come with tests
- README images are generated from `docs/design/` (banner, architecture, context gateway) and `apps/desktop/` (screenshots, `?lang=en|zh`). If you change them, regenerate the light and dark versions in both languages
