#!/usr/bin/env bash
# Build the Python core into a single executable that the desktop app ships
# as a Tauri sidecar, so users don't need Python installed.
# Output: apps/desktop/src-tauri/binaries/meli-core-<target-triple>[.exe]
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
triple="$(rustc -vV | sed -n 's/^host: //p')"
ext=""
case "$triple" in *windows*) ext=".exe" ;; esac
out="$root/apps/desktop/src-tauri/binaries"
mkdir -p "$out"
cd "$root/core"
uv sync --quiet --locked
uv run --quiet --with "pyinstaller>=6.10" pyinstaller \
  --onefile --name meli-core --noconfirm --clean \
  --distpath "$root/.dev/pyinstaller/dist" --workpath "$root/.dev/pyinstaller/build" \
  --specpath "$root/.dev/pyinstaller" \
  --collect-submodules uvicorn --collect-submodules meli \
  src/meli/__main__.py >/dev/null
cp "$root/.dev/pyinstaller/dist/meli-core$ext" "$out/meli-core-$triple$ext"
echo "built $out/meli-core-$triple$ext"
