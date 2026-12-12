#!/usr/bin/env bash
# Exercise the wheel, not the editable checkout. All state lives in one temporary home.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
cd "$root/core"
uv build --wheel --out-dir "$scratch"
uv export --locked --no-dev --no-emit-project -o "$scratch/deps.txt" >/dev/null
uv venv "$scratch/env"
python="$scratch/env/bin/python"
uv pip install --python "$python" -r "$scratch/deps.txt" "$scratch"/*.whl playwright==1.61.0
cd "$scratch"
env -i PATH="$PATH" HOME="$scratch" "$python" -I "$root/scripts/check-desktop.py" --fresh
