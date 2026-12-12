# Personal core

Run from this directory. The desktop connects to the local service on port 8766.

```sh
uv sync --locked
uv run pytest
uv run python -m meli.personal.demo
uv run meli-personal --help
uv run meli
```
