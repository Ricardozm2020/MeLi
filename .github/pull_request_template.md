## What and why

<!-- What does this change, and why? Link the issue if there is one. -->

## How I verified it

- [ ] `cd core && uv run ruff check . && uv run ruff format --check . && uv run pytest`
- [ ] `cd apps/desktop && pnpm build` (if the desktop app changed)
- [ ] `scripts/gen-api.sh` (if core endpoints or models changed)

## Privacy

<!-- Does this change what data is stored, shared with other agents, or sent over the network? -->
