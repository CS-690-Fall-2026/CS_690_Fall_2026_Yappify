# AGENTS.md - Yappify Coding Agent Instructions

These instructions apply to AI coding assistants working anywhere in the Yappify repository.
## Project and technology
Yappify is a CS 690 short-form audio-sharing application. Features: recording and uploading audio, publishing clips with titles, descriptions, #tags and transcripts, feed and swipe playback, comments, likes, follows, profiles and search. Advanced recommendations, messaging and live streaming are out of scope.
- **Frontend:** React 19, TypeScript, Vite (`frontend/`); Playwright for browser tests.
- **Backend:** Python 3.14, FastAPI, Pydantic v2, SQLite (`backend/`), implemented; pytest for backend and API tests.
- **Media:** `ffmpeg` and `ffprobe` **9.1 or newer** (server-side validation and duration; the backend refuses to start below the floor — see `docs/backend-design.md` §11). `make toolchain` provides them: it keeps a system pair that meets the floor and otherwise installs the pinned static build into the gitignored `.toolchain/`, so `make install/run/test/demo` need no manual setup.
- Preserve existing architecture, conventions, dependencies, and API contracts. No new frameworks or large dependencies without approval.
## Repository layout
```text
CS_690_Fall_2026_Yappify/
├── AGENTS.md                 # Agent instructions
├── LEDGER.md                 # Task execution and verification log
├── README.md                 # Setup and usage
├── backend/
│   ├── app/                  # main, config, deps, db, schemas, errors, audio_validation
│   │   └── api/              # system, users, follows, uploads, recordings, clips, interactions
│   ├── requirements.txt      # Pinned runtime, test and transitive dependencies
│   └── tests/                # Backend unit, db and property tests
├── docs/
│   ├── backend-design.md     # API contract (§11 = contract v2), data model, invariants
│   ├── architecture.md, backlog.md, traceability.md, openapi.json
│   ├── design/               # Sprint specifications
│   ├── plans/                # Approved implementation plans
│   ├── evidence/             # Research and decisions
│   └── submission/           # Course deliverables
├── frontend/
│   ├── src/
│   │   ├── audio/            # Recording, upload validation, WAV encoding
│   │   ├── components/       # Views and clip UI (PublishClipForm, ClipCard, ...)
│   │   ├── context/          # Auth and alert providers
│   │   ├── data/             # Typed API client
│   │   ├── styles/app.css    # Presentation layer
│   │   ├── utils/            # Duration and tag helpers
│   │   └── App.tsx, main.tsx
│   ├── tests/                # Playwright: acceptance, integration, unit, property
│   ├── playwright.config.ts, vite.config.ts, package.json, package-lock.json
├── prompts/                  # Agent prompt templates and records
└── tests/
    ├── api/                  # API acceptance tests (v2 baseline: tag api-tests-v2)
    └── characterization/     # Legacy data-module baseline, outside `npm test`
```
## Exact commands
Verify each documented command on a fresh clone before claiming it works. Record failures and missing prerequisites. Re-verify affected commands whenever dependencies or setup change.
**Frontend (`frontend/`):**
1. Install: `cd frontend && npm ci && npx playwright install chromium`
2. Run app: `cd frontend && npm run dev`
3. Production: `cd frontend && npm run build && npm run preview`
4. Tests: `cd frontend && npm test`
5. Coverage: `cd frontend && npm run test:coverage` (`scripts/coverage.mjs`, fails below the configured threshold).

**Backend (`backend/`, requires `ffmpeg` and `ffprobe` 9.1+; `make toolchain` provisions them):**
1. Install: `cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. Run app: `cd backend && uvicorn app.main:app --reload`
3. Tests: `cd backend && .venv/bin/python -m pytest`
4. API acceptance (from repo root): `backend/.venv/bin/python -m pytest tests/api`
5. Coverage: `cd backend && .venv/bin/python -m pytest --cov=app --cov-report=term-missing`

Verified 2026-12-10: backend `pytest` 82 passed; `tests/api` 75 passed; `cd frontend && npm test` 36 passed; `npm run build` succeeds. `npm ci` and `npx playwright install chromium` were last verified on a fresh clone 2026-12-08; re-run both on a new machine.
## Mandatory approval workflow
**Before editing, creating, deleting, renaming, or formatting any file:**
1. Read relevant code and documentation, especially `docs/design/`, `docs/plans/`, `docs/traceability.md`, and `LEDGER.md`, without modifying files.
2. Present a concise plan listing files, changes, risks, and tests.
3. **Stop and wait for explicit user approval.** A task request alone is not approval.
4. Make only approved changes. Obtain new approval if scope changes.
5. Report files changed, exact tests run, results, and unexecuted tests. Never claim unexecuted tests passed.
This applies to small fixes and documentation edits. Read-only inspection and planning require no approval.
## API contract
- **Contract location:** `docs/backend-design.md` is authoritative: data model, validation order, error shape, endpoints. §1–§10 record the shipped v1 contract; **§11 records contract v2** (integer user ids, `X-User-Id` header, comments/likes/follows, published multi-clip uploads, pagination) and supersedes v1 where they disagree.
- **Contract-change rule:** Change the contract **only after the team has changed it first**. Never modify it unilaterally to fit implementation code, frontend calls, or tests.
- **Documented amendments:** a ratified contract change may require updating assertions that encode the old contract. Record every changed assertion in `LEDGER.md` and in the contract; never use this route to make a failing test pass.
## Testing rules
- **Source of truth:** Derive tests from acceptance criteria in `docs/design/`, `docs/traceability.md`, `frontend/docs/`, and `docs/backend-design.md`, not existing implementation code.
- **Acceptance-test immutability:** Never edit, delete, skip (`test.skip` / `.only`), or weaken tests/assertions in `frontend/tests/acceptance/ac-*.spec.ts`, `tests/api/`, or `tests/characterization/` to make them pass. Baselines: v1 `m2-tests-locked` / `final-tests-locked`; v2 `ui-tests-v2` / `api-tests-v2`. The characterization suite records legacy behaviour and currently diverges on 9 of 44 cases because the legacy data module was replaced; it is not part of `npm test`.
- **Completion gate:** Run `cd frontend && npm test`, `cd backend && .venv/bin/python -m pytest`, and `backend/.venv/bin/python -m pytest tests/api`. Confirm all pass before reporting completion.
- **Per-task gate:** Before each backend commit, run the test file that pins the task's behaviour (e.g. `backend/.venv/bin/python -m pytest tests/api/test_ac07_uploads.py`) from the repository root. `cd backend && python -m pytest` collects only `backend/tests/`.
## Git and ledger rules
- **One task per commit:** Exactly one atomic git commit per task; do not combine or split unrelated work.
- **Commit format:** Include task number and AC ID, e.g., `Task 4 (AC-02): add feed audio playback controls`.
- **Ledger:** Append exactly one `LEDGER.md` entry per completed task with task number, AC ID, summary, exact test/coverage commands and results, and commit hash/message.
## Protected files and directories
**Do not modify, replace, delete, rename, or auto-format these paths without explicit authorization for the specific change in the approved plan:**
- `AGENTS.md`, `README.md` — agent instructions and documentation.
- `frontend/tests/acceptance/ac-*.spec.ts` — acceptance tests.
- `tests/api/`, `tests/characterization/` — acceptance and characterization suites.
- `.github/`, `.gitignore` — automation and Git configuration.
- `frontend/package-lock.json` and other lockfiles — dependency resolution.
- `.env`, `.env.*`, secrets, credentials, and private keys — sensitive configuration.
- `.venv/`, `node_modules/`, `dist/`, `build/`, `coverage/`, `playwright-report/`, `test-results/`, `__pycache__/` — generated artifacts.

Never disclose or commit secrets, generated output, or local environment files.
## Coding expectations
- Keep changes minimal, approved, and compatible with current interfaces.
- Use typed TypeScript and idiomatic Python/FastAPI.
- Add/update unit or integration tests for behavior changes without altering acceptance tests.
- Authentication is header-only (`X-User-Id`) for the course demo; passwords are out of scope. Do not treat it as production auth.
- Avoid unrelated refactoring, upgrades, schema, deployment, or CI changes.
- Prioritize reliable audio playback and persistence.
- If instructions conflict with a user request, identify the conflict in the plan and obtain approval.
