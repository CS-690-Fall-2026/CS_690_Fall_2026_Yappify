#!/usr/bin/env bash
# Run every test suite in the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=scripts/toolchain.sh
source scripts/toolchain.sh
export YAPPIFY_DB_PATH="$(mktemp -d)/pytest.db"
backend/.venv/bin/python -m pytest backend/tests -q
backend/.venv/bin/python -m pytest tests/api -q
backend/.venv/bin/python -m pytest tests/api_s11 -q   # S-11, fake engine only
( cd frontend && npm test )
# tests/characterization/ records the retired v1 data module and is expected to
# diverge (docs/backend-design.md §11); run it with `make characterize`.
echo "ALL GATING SUITES GREEN"
