#!/usr/bin/env bash
# Start the backend and the page together; Ctrl-C stops both.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=scripts/toolchain.sh
source scripts/toolchain.sh
( cd backend && exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 ) &
BACK=$!
trap 'kill "$BACK" 2>/dev/null || true' EXIT INT TERM
( cd frontend && exec npm run dev )
