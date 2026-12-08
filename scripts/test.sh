#!/usr/bin/env bash
# Run every test suite in the repository.
set -euo pipefail
cd "$(dirname "$0")/.."
export YAPPIFY_DB_PATH="$(mktemp -d)/pytest.db"
backend/.venv/bin/python -m pytest backend/tests -q
backend/.venv/bin/python -m pytest tests/api -q
( cd frontend && npm test )
( cd frontend && npx playwright test -c playwright.characterization.config.ts )
echo "ALL SUITES GREEN"
