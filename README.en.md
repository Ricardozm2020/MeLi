# MeLi

[中文](README.md)

**A personal agent that keeps your data in your hands and actually remembers you.**

> Status: early skeleton, not usable yet.

MeLi builds on [nanobot](https://github.com/HKUDS/nanobot) for general agent capabilities and focuses on three things:

- **Context gateway**: MeLi holds your data and memory. When it delegates work to other agents such as Claude Code or Codex, it shares only the minimal context needed; sensitive items need your approval, secrets never leave your machine, and every disclosure is audited.
- **Inspectable memory**: every memory can be viewed, edited and deleted, with its provenance.
- **Built-in messaging**: end-to-end encrypted messaging on Matrix, where humans and agents collaborate in the same rooms.

See [docs/positioning.md](docs/positioning.md) and [docs/architecture.md](docs/architecture.md) (Chinese).

## Run locally

```bash
cd core && uv sync && uv run pytest && uv run meli
cd apps/desktop && pnpm install && pnpm tauri dev
```

## License

[Apache-2.0](LICENSE)
