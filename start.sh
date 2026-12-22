#!/usr/bin/env bash
# Render / production start script — run from repository root.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${ROOT}:${ROOT}/backend"

exec python -m uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-43123}" \
  --app-dir "${ROOT}/backend"
