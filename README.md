# MeLi

[简体中文](README.zh-CN.md) · Local personal agent preview

Follow a commitment across sessions, compare it with new evidence and decide whether to continue, defer or withdraw. The bilingual task panel connects to a local Python service. The current review executor simulates work. It cannot publish replies.

From the repository root, run the keyless replay, then start the service.

```sh
cd core
uv sync --locked
uv run python -m meli.personal.demo
uv run meli
```

In a second terminal, from the repository root, run the desktop UI.

```sh
cd apps/desktop
pnpm install --frozen-lockfile
pnpm dev
```

Open http://localhost:1420. The service binds to 127.0.0.1 on port 8766. The new workspace starts empty at ~/.meli-personal. The room prototype's clients, credentials, database and approvals are not used. See [security limits](SECURITY.md) and [contributing](CONTRIBUTING.md).
