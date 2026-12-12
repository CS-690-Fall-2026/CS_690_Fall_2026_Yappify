#!/usr/bin/env bash
# Mutation testing: measure whether the suites actually detect broken behaviour.
#
# A passing suite says the code is not obviously wrong; a mutation score says how
# much of the code a test would have to break before anything complained. Both
# runners mutate a disposable copy (`backend/mutants/`, `frontend/.stryker-tmp/`),
# both gitignored, so a run never leaves mutated source behind.
#
#   ./scripts/mutation.sh            # backend + frontend
#   ./scripts/mutation.sh backend    # mutmut only
#   ./scripts/mutation.sh frontend   # Stryker only
#   MUTATION_ALLOW_DIRTY=1 ...       # measure an uncommitted tree on purpose
#   MUTATION_WIPE=1 ...              # start from scratch (default keeps the cache)
#
# Both caches are reused across runs, which is why only changed files are re-tested.
set -euo pipefail
cd "$(dirname "$0")/.."

target="${1:-all}"
case "$target" in
  all | backend | frontend) ;;
  *)
    echo "usage: $0 [all|backend|frontend]" >&2
    exit 2
    ;;
esac

# A score only describes a commit if the tree matches one. mutmut copies the
# working tree wholesale, so uncommitted edits silently become mutants and a
# half-finished change shows up as an unkillable survivor.
if [[ "${MUTATION_ALLOW_DIRTY:-0}" != "1" && -n "$(git status --porcelain)" ]]; then
  echo "refusing to run: the working tree has uncommitted changes" >&2
  git status --short >&2
  echo "commit or stash them, or set MUTATION_ALLOW_DIRTY=1 to measure anyway" >&2
  exit 1
fi

if [[ "${MUTATION_WIPE:-0}" == "1" ]]; then
  rm -rf backend/mutants frontend/.stryker-tmp
fi

run_backend() {
  if ! backend/.venv/bin/python -c "import mutmut" 2>/dev/null; then
    echo "mutmut is not installed: backend/.venv/bin/python -m pip install -r backend/requirements.txt" >&2
    exit 1
  fi
  echo "== backend: mutmut $(backend/.venv/bin/python -m mutmut --version) =="
  ( cd backend && .venv/bin/mutmut run --max-children "$(nproc)" )
  local survivors
  survivors=$( cd backend && .venv/bin/mutmut results | wc -l )
  echo "backend survivors: $survivors  (inspect: cd backend && .venv/bin/mutmut browse)"
}

run_frontend() {
  if [[ ! -d frontend/node_modules/@stryker-mutator/core ]]; then
    echo "Stryker is not installed: cd frontend && npm ci" >&2
    exit 1
  fi
  echo "== frontend: Stryker =="
  ( cd frontend && npx stryker run )
}

[[ "$target" == "all" || "$target" == "backend" ]] && run_backend
[[ "$target" == "all" || "$target" == "frontend" ]] && run_frontend

echo "mutation run complete"
