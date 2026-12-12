#!/usr/bin/env bash
# Locked-suite guard (AGENTS.md "Testing rules", docs/backend-design.md §11).
#
# The frozen suites may gain files, but a locked acceptance test may never be deleted, and the UI
# acceptance suite may never be edited at all. Baseline tags are pushed, so CI and a fresh clone
# both resolve them.
set -euo pipefail
cd "$(dirname "$0")/.."

status=0
report() {
  printf '::error::%s\n' "$1"
  status=1
}

# tests/api: three modifications are ratified and recorded (LEDGER Entries 96 and 99), so edits are
# tolerated until the baseline tag moves. Deleting a locked test is never tolerated.
if git diff --name-status api-tests-v2 -- tests/api | grep -qE '^D'; then
  report "tests/api: a locked acceptance test was deleted"
fi

# The UI acceptance suite is immutable. Additions are fine (ac-11 arrived after the tag).
if git diff --name-status ui-tests-v2 -- 'frontend/tests/acceptance/*.spec.ts' | grep -qE '^(M|D)'; then
  report "frontend/tests/acceptance: a locked acceptance spec was modified or deleted"
fi

if git diff --name-status final-tests-locked -- tests/characterization | grep -qE '^(M|D)'; then
  report "tests/characterization: the legacy baseline was modified or deleted"
fi

if [ "$status" -ne 0 ]; then
  echo "Locked suites must not be edited or removed. Amend the contract first (docs/backend-design.md §11)."
fi

exit "$status"
