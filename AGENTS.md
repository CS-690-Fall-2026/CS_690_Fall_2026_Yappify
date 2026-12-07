# AGENTS.md - Yappify Coding Agent Instructions

These instructions apply to AI coding assistants working anywhere in the Yappify repository.
## Project and technology
Yappify is a CS 690 short-form audio-sharing application. Core features: publishing audio clips with captions and tags, feed playback, likes/unlikes, following creators, and creator profiles. Comments are optional and first to cut. Advanced recommendations, messaging, and live streaming are out of scope.
- **Frontend:** React 19, TypeScript, Vite (`frontend/`); Playwright for acceptance tests.
- **Backend:** Python, FastAPI (`backend/`; environment scaffolded, application code not yet written); pytest for backend tests.
- Preserve existing architecture, conventions, dependencies, and API contracts. No new frameworks or large dependencies without approval.
## Repository layout
```text
CS_690_Fall_2026_Yappify/
├── AGENTS.md                 # Agent instructions
├── LEDGER.md                 # Task execution and verification log
├── README.md                 # Setup and usage
├── backend/                  # FastAPI backend
│   ├── app/                  # FastAPI application (api/, db.py, schemas.py, audio_validation.py)
│   ├── requirements.txt      # Pinned backend and API-test dependencies
│   └── tests/                # Backend unit, db and property tests
├── docs/
│   ├── backend-design.md     # Authoritative API contract, data model, and invariants
│   ├── backlog.md            # Prioritized backlog
│   ├── traceability.md       # Stories, ACs, plans, tests
│   ├── design/               # Sprint specifications
│   ├── evidence/             # Interviews and decisions
│   ├── plans/                # Approved implementation plans
│   └── submission/           # Course deliverables
├── frontend/
│   ├── docs/                 # Frontend AC specifications
│   ├── src/
│   │   ├── audio/            # Recording and playback
│   │   ├── components/       # UI components
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── tests/                 # Playwright tests and fixtures
│   ├── dev-server.mjs
│   ├── package.json
│   ├── package-lock.json
│   ├── playwright.config.ts
│   └── vite.config.ts
├── prompts/                  # Agent prompt templates
└── tests/                    # Root-level test packages
    ├── api/                  # Locked API acceptance tests (tag final-tests-locked)
    └── characterization/     # Characterization suite for the legacy data module
```
## Exact commands (fresh clone)
Execute and verify each documented command on a fresh clone before claiming it works. Record failures and missing prerequisites. Re-verify affected commands whenever dependencies or setup change.
**Frontend (`frontend/`):**
1. Install: `cd frontend && npm ci && npx playwright install chromium`
2. Run app: `cd frontend && npm run dev`
3. Production: `cd frontend && npm run build && npm run preview`
4. Tests: `cd frontend && npm test`
`npm test` runs Playwright via `package.json`. **Coverage:** `cd frontend && npm run test:coverage` runs `scripts/coverage.mjs` across the Playwright suites.

**Backend (`backend/`, once scaffolded — requires `ffmpeg` and `ffprobe` on `PATH`):**

1. Install: `cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. Run app: `cd backend && uvicorn app.main:app --reload`
3. Tests (backend): `cd backend && python -m pytest`
4. Tests (API acceptance, from repo root): `python -m pytest tests/api`
5. Coverage: `cd backend && python -m pytest --cov=app --cov-report=term-missing`

Backend commands were partially verified on 2026-12-06: `backend/.venv` was created with the pinned set and `backend/.venv/bin/python -m pytest tests/api --collect-only -q` collects 75 tests with 0 errors. Run, tests and coverage remain unverified until the backend is scaffolded; verify each on a fresh clone before claiming success.
## Mandatory approval workflow
**Before editing, creating, deleting, renaming, or formatting any file:**
1. Read relevant code and documentation, especially `docs/design/`, `docs/plans/`, `docs/traceability.md`, and `LEDGER.md`, without modifying files.
2. Present a concise plan listing files, changes, risks, and tests.
3. **Stop and wait for explicit user approval.** A task request alone is not approval.
4. Make only approved changes. Obtain new approval if scope changes.
5. Report files changed, exact tests run, results, and unexecuted tests. Never claim unexecuted tests passed.
This applies to small fixes and documentation edits. Read-only inspection and planning require no approval.
## API contract
- **Contract location:** `docs/backend-design.md` defines the authoritative data model, validation rules, error shape, and API contract.
- **Contract-change rule:** Change `docs/backend-design.md` (the API contract) **only after the team has changed it first**. Never modify the contract unilaterally to fit implementation code, frontend calls, or tests.
## Testing rules
- **Source of truth:** Derive tests from acceptance criteria in `docs/design/`, `docs/traceability.md`, `frontend/docs/`, and `docs/backend-design.md`, not existing implementation code.
- **Acceptance-test immutability:** Never edit, delete, skip (`test.skip` / `.only`), or weaken tests/assertions in `frontend/tests/acceptance/ac-*.spec.ts`, `tests/api/`, or `tests/characterization/` to make them pass. The root suites are frozen at tag `final-tests-locked`; the characterization suite records legacy behaviour and fails where replacement intentionally diverges. Fix application code instead, or stop and report.
- **Completion gate:** Run `cd frontend && npm test` and, once backend exists, `cd backend && python -m pytest` and `python -m pytest tests/api`. Confirm all tests pass before reporting completion.
- **Per-task gate:** Before each backend commit, run only the test file that pins the task's behaviour (e.g. `backend/.venv/bin/python -m pytest tests/api/test_ac07_uploads.py`) from the repository root. Use `backend/.venv/bin/python`; `cd backend && python -m pytest` collects only `backend/tests/` and exits 5 while that directory holds no tests.
## Git and ledger rules
- **One task per commit:** Exactly one atomic git commit per task; do not combine or split unrelated work.
- **Commit format:** Include task number and AC ID, e.g., `Task 4 (AC-02): add feed audio playback controls`.
- **Ledger:** Append exactly one `LEDGER.md` entry per completed task with task number, AC ID, summary, exact test/coverage commands and results, and commit hash/message.
## Protected files and directories
**Do not modify, replace, delete, rename, or auto-format these paths without explicit authorization for the specific change in the approved plan:**
- `AGENTS.md`, `README.md` — agent instructions and documentation.
- `frontend/tests/acceptance/ac-*.spec.ts` — acceptance tests.
- `tests/api/`, `tests/characterization/` — locked API acceptance and characterization tests (tag `final-tests-locked`).
- `.github/`, `.gitignore` — automation and Git configuration.
- `frontend/package-lock.json` and other lockfiles — dependency resolution.
- `.env`, `.env.*`, secrets, credentials, and private keys — sensitive configuration.
- `.venv/`, `node_modules/`, `dist/`, `build/`, `coverage/`, `playwright-report/`, `test-results/`, `__pycache__/` — generated artifacts.

Never disclose or commit secrets, generated output, or local environment files.
## Coding expectations
- Keep changes minimal, approved, and compatible with current interfaces.
- Use typed TypeScript and idiomatic Python/FastAPI.
- Add/update unit or integration tests for behavior changes without altering acceptance tests.
- Avoid unrelated refactoring, upgrades, schema, authentication, deployment, or CI changes.
- Prioritize reliable audio playback and persistence.
- If instructions conflict with a user request, identify the conflict in the plan and obtain approval.
