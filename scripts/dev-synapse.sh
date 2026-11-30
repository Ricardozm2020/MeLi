#!/usr/bin/env bash
# Start a throwaway Synapse homeserver on http://localhost:8008 with open
# registration, for local development and the Matrix integration tests.
#   scripts/dev-synapse.sh            # foreground
#   scripts/dev-synapse.sh --daemon   # background, waits until ready
# Data lives in .dev/synapse (git-ignored). Never expose this server publicly.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dir="$root/.dev/synapse"
mkdir -p "$dir"
cd "$dir"
if [ ! -x .venv/bin/python ]; then
  uv venv --quiet --python 3.12 .venv
  uv pip install --quiet --python .venv/bin/python "matrix-synapse>=1.100"
fi
if [ ! -f homeserver.yaml ]; then
  .venv/bin/python -m synapse.app.homeserver --server-name localhost \
    --config-path homeserver.yaml --generate-config --report-stats=no >/dev/null
  sed -i.bak '/- ::1/d' homeserver.yaml
  cat >> homeserver.yaml <<'YAML'

enable_registration: true
enable_registration_without_verification: true
rc_message: {per_second: 1000, burst_count: 1000}
rc_registration: {per_second: 1000, burst_count: 1000}
rc_joins: {local: {per_second: 1000, burst_count: 1000}}
rc_login:
  address: {per_second: 1000, burst_count: 1000}
  account: {per_second: 1000, burst_count: 1000}
YAML
fi
if [ "${1:-}" = "--daemon" ]; then
  .venv/bin/python -m synapse.app.homeserver -c homeserver.yaml >synapse.log 2>&1 &
  for _ in $(seq 1 60); do
    curl -sf http://localhost:8008/_matrix/client/versions >/dev/null && { echo "Synapse ready on :8008"; exit 0; }
    sleep 1
  done
  tail -20 synapse.log; exit 1
fi
exec .venv/bin/python -m synapse.app.homeserver -c homeserver.yaml
