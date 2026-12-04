# AGENTS.md

Checks: `cd core && uv run ruff check . && uv run ruff format --check . && uv run pytest`; desktop: `cd apps/desktop && pnpm build`.

- Anything that leaves the machine (another agent, the model provider, the network) goes through `ContextBroker` and is audited. Treat a new outbound path as a privacy change and ask first.
