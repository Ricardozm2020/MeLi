#!/usr/bin/env bash
# Regenerate the desktop app's typed API client from the core's OpenAPI schema.
# Run after changing any core endpoint or model; CI fails if the output drifts.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
(cd "$root/core" && uv run --quiet python -c \
  "import json; from meli.app import create_app; from meli.config import Settings; \
   print(json.dumps(create_app(Settings(storage='memory')).openapi(), indent=2, sort_keys=True))") \
  > "$root/apps/desktop/src/api/openapi.json"
(cd "$root/apps/desktop" && pnpm exec openapi-typescript src/api/openapi.json -o src/api/schema.d.ts >/dev/null)
echo "updated apps/desktop/src/api/{openapi.json,schema.d.ts}"
