# Yappify — Final Milestone

## 1. Deliverable Index

| Deliverable | Paths / Tags |
|---|---|
| 1. Follow-up and scope | `FINAL.md` §3 (§3.4: team-approved backend design decisions, 2026-12-06; §3.5: team review record) |
| 2. Backend design | `docs/backend-design.md` (2a: §3; 2b: §4–§5; 2c: §7–§8), `FINAL.md` §4, `docs/openapi.json` (pending implementation) |
| 3. Backend design | `docs/architecture.md`|
| 5a. Characterization tests | `tests/characterization/clips.characterization.spec.ts`, `frontend/playwright.characterization.config.ts`, `FINAL.md` §5 |
| 6c. Backend mutation score | `backend/pyproject.toml` (`[tool.mutmut]`), `backend/tests/unit/test_mutation_kills.py`, `evidence/final/mutation-backend.txt`, `FINAL.md` §6 |
| Traceability matrix | `FINAL.md` §7 (`S-1`/`AC-1`, `S-7`/`AC-7`) |


## 2. Team Roles

Frontend - Ben
Backend - Josh
Infra - Luke

## 3. Milestone 2 Follow-up and Scope

### 3.1 Milestone 2 Follow-up

No items.

### 3.2 Unfinished Work from Milestone 2

Milestone 2 concluded with 43 passing tests and no failing tests. Both AC-1 and AC-7 passed, and the locked acceptance tests remained unchanged. However, several review findings and limitations were carried forward.

| Finding | Unfinished Work | Planned Resolution |
|---|---|---|
| TW-001 | No tests verify successful MP3 and M4A uploads or their normalized MIME types. | Add tests for both supported formats and verify MIME normalization. |
| TW-002 | The validation order and ownership-first deviation are not tested. | Add tests that verify validation order and error precedence. |
| CR-001, CR-002 | Loading-state accessibility and focus restoration after removal. | Review accessibility behavior during frontend integration. |
| CR-003, TW-008 | File picker configuration and related controls are not fully verified. | Align the file picker with supported formats and add relevant tests. |
| CR-004, TW-006 | Playback object URL cleanup is not tested. | Add tests for cleanup after replacement and removal. |
| CR-005 | Changes outside the original S-7 implementation plan require separate approval. | Review and document the affected files and README changes. |
| TW-003, TW-007 | Test naming and implementation-derived expected values. | Review traceability and test expectations without modifying locked tests unnecessarily. |
| TW-004, TW-005, TW-010 | Weak cancellation and clip-preservation tests. | Strengthen tests to verify observable behavior and stored data preservation. |
| TW-009, TW-011, TW-013 | Error handling, timeout reliability, rejection assertions, and coverage limitations. | Improve test assertions and reassess coverage during final verification. |
| TW-012 | Network requests and persistent storage were not tested. | Introduce a persistent backend and verify storage through API and restart tests. |
| Frontend coverage | Existing coverage results do not include the completed upload UI components. | Re-measure coverage for both stories. |
| Display issues | Duplicate Yappify heading and inconsistent recording duration displays. | Review and address during frontend integration. |
| S-1 open questions | Maximum recording duration and interrupted-recording recovery remain undecided. | Resolve relevant questions before implementing backend behavior that depends on them. |

The final milestone will also replace temporary browser-memory storage with persistent database storage.

### 3.3 Scope

**S-1 — Record an Audio Clip**

- **Evidence:** E-12, E-13.
- **Acceptance criterion:** AC-1.
- **Current functionality:** Users can record audio, stop an active recording, and play back the completed recording. Microphone permission errors are handled.
- **Remaining work:** Connect completed recordings to the backend and ensure that saved recordings remain available after restarting the system.

**S-7 — Upload Existing Audio**

- **Evidence:** E-8, E-16, A-4.
- **Acceptance criterion:** AC-7.
- **Current functionality:** Users can confirm ownership, select a supported audio file, and play back the validated file as an unpublished clip. Unsupported formats, invalid audio, and duration violations are rejected.
- **Remaining work:** Move audio validation and persistent storage to the backend, connect the existing frontend data module to the API, and ensure uploaded clips survive system restarts.

**Additional Stories**

No additional stories are currently planned. The final milestone focuses on completing S-1 and S-7 end to end.

**Non-goals**

- Publishing or sharing audio clips.
- Audio editing or trimming.
- Audio transcription.
- Audio format conversion.

### 3.4 Backend Design Decisions (Team-Approved 2026-12-06)

These are the design decisions for the final milestone, separate from the unfinished Milestone 2 work in §3.2. They were drafted with AI assistance, revised by the student reviewer, and **approved by the team on 2026-12-06**; ratification lines are in `docs/design/S-1.md` §5/§8 and `docs/design/S-7.md` §8. Full details are in `docs/backend-design.md` §1–§2.

| ID | Proposed resolution |
|---|---|
| OQ-1 | No maximum recording duration for this milestone. |
| OQ-2 | Server-measured duration is the authoritative stored duration. |
| OQ-3 | Network and server upload failures map to `UploadFailedError`. |
| OQ-4 | Ownership confirmation is enforced on every upload request and not stored. |
| OQ-5 | One current recording and one current upload per user; both may coexist and remain unpublished; recording deletion is out of scope. |
| OQ-6 | The server independently validates recorded audio content and duration, including WebM; S-7 format restrictions do not apply to S-1. |
| OQ-7 | 50 MiB (52,428,800-byte) recording request limit as a technical safeguard; the S-7 limit of 20,971,520 bytes is unchanged. |
| OQ-8 | Only completed recordings are submitted; interrupted-recording recovery is out of scope. |
| OQ-9 | Raw binary request bodies. |
| OQ-10 | HTTP Range support is deferred. |
| OQ-11 | Local recording playback is preserved if saving fails, with a separate "not saved" message. |
| OQ-12 | The backend owns the mock current user. |

Amendments to earlier decisions (team-approved 2026-12-06; now recorded in `docs/design/S-1.md` §5/§8 and `docs/design/S-7.md` §8):

| ID | Amends | Summary |
|---|---|---|
| AM-01 | S-7 decision 7 | Uploads persist in SQLite and survive refreshes and restarts. |
| AM-02 | S-7 decision 8 | Uploads are sent to the backend; the backend owns the mock user. |
| AM-03 | S-7 decision 9 | The server is authoritative; declared-format failures → `UnsupportedFormatError`, content contradictions → `InvalidAudioError`. |
| AM-04 | S-7 decision 10 | Duration is measured from decoded samples on the server, unrounded. |
| AM-05 | S-7 decision 12 | Validation order VR-01; `UploadFailedError` also covers network, server, and storage failures. |
| AM-06 | S-7 decision 13 | Confirmation enforced in the frontend and backend; still not stored. |
| AM-07 | S-7 decision 14 | The playback Blob holds the stored original bytes. |
| AM-08 | S-7 decision 16 | Adds `tests/api/` and `tests/characterization/`. |
| AM-09 | S-1 open questions 1–2 | Resolved as OQ-1 and OQ-8. |
| AM-10 | S-1 (new) | Recordings persist and are validated server-side; MIME derived from content; 50 MiB cap; local playback kept on save failure. |
| AM-11 | S-1 §5 | Duration finite and ≥ 0; recordings with no decodable samples are rejected. |

Protected files that will need separate authorization before implementation: `AGENTS.md`, `README.md` (`.gitignore` was authorized and updated 2026-12-06; see commit `82a0abf`).

### 3.5 Team Review of the Backend Plan (2026-12-06)

The team approved OQ-1–OQ-12 and AM-01–AM-11 as written and confirmed `docs/plans/backend-plan.md`. Ratification is recorded in `docs/design/S-7.md` §8 (decisions 7, 8, 9, 10, 12, 13, 14, 16) and `docs/design/S-1.md` §5/§8.

**One concrete plan change was requested:** API documentation must be verified, not assumed. Task 12 now requires `GET /docs` (Swagger UI) and `GET /openapi.json` to answer 200, a schema-completeness test at `backend/tests/unit/test_openapi_contract.py`, absence of the test-only reset route from the schema, and a deterministic `docs/openapi.json` (`sort_keys=True`, `indent=2`) export. Rationale: FastAPI generates Swagger automatically, so the risk is not missing documentation but claiming documentation the running app does not expose. An offline fresh clone also cannot render Swagger UI (its assets are CDN-hosted), so `/openapi.json` is the offline proof.

Plan question 1 (requirements location) was answered yes: `requirements.txt` moves to `backend/requirements.txt`, matching `AGENTS.md`. Plan question 2 (two-step async sequence) was confirmed. The environment (`backend/.venv` with the pinned set) was built and verified on 2026-12-06.

## 4. Invariant Table

**Status: planned and unverified.** No invariant below is implemented or tested yet. Enforcement locations and tests are plans from `docs/backend-design.md` §8; actual enforcement locations and test results will be added only after test-first implementation.

| ID | Invariant | Planned enforcement | Planned verifying test | Status |
|---|---|---|---|---|
| INV-01 | Every clip has exactly one existing owner; the owner never comes from the request. | FK with `foreign_keys=ON`; service uses the server-side mock user | `backend/tests/db/test_constraints.py::test_inv01_fk_enforced`; `tests/api/test_ac01_ac07_basics.py::test_ac01_ac07_health_and_current_user` | Planned — not implemented, not verified |
| INV-02 | At most one current upload per user. | `UNIQUE(owner_id, source)`; replace transaction | `backend/tests/db/test_constraints.py::test_inv02_unique_upload_slot` | Planned — not implemented, not verified |
| INV-03 | At most one current recording per user; it coexists with the upload. | `UNIQUE(owner_id, source)` | `tests/api/test_ac01_recordings.py::test_ac01_new_recording_replaces_previous`; `tests/api/test_ac01_ac07_coexistence.py::test_ac01_ac07_recording_and_upload_coexist` | Planned — not implemented, not verified |
| INV-04 | Uploads are MP3, WAV, or M4A with a normalized MIME type, and content matches the declared format. | VR-01 steps 2 and 5; DB CHECK; Pydantic `Literal` | `tests/api/test_ac07_uploads.py::test_ac07_accepts_mp3_wav_m4a_normalized_mime`, `::test_ac07_unsupported_declared_format_415`, `::test_ac07_invalid_audio_422_reasons` | Planned — not implemented, not verified |
| INV-05 | Upload duration is finite, greater than 0 and at most 60 s, measured from decoded samples, unrounded. | VR-01 step 6; DB CHECK; Pydantic constraints | `tests/api/test_ac07_uploads.py::test_ac07_duration_limit_422_boundaries`, `::test_ac07_misleading_header_duration_uses_decoded_audio` | Planned — not implemented, not verified |
| INV-06 | Uploads ≤ 20,971,520 bytes; recordings ≤ 52,428,800 bytes (OQ-7, approved 2026-12-06). | Streaming byte limit; DB CHECK | `tests/api/test_ac07_uploads.py::test_ac07_file_too_large_413`, `::test_ac07_exact_size_limit_accepted`; `tests/api/test_ac01_recordings.py::test_ac01_recording_too_large_413` | Planned — not implemented, not verified |
| INV-07 | Audio is a nonempty BLOB and `byte_size` equals its length. | Nonempty check; `STRICT`; CHECK | `backend/tests/db/test_constraints.py::test_inv07_blob_type_and_size` | Planned — not implemented, not verified |
| INV-08 | Stored and served bytes are identical to the received bytes. | SHA-256 verified on read-back before commit and before serving | `tests/api/test_ac01_ac07_audio.py::test_ac01_ac07_audio_bytes_roundtrip_identical`, `::test_ac01_ac07_stored_hash_mismatch_returns_500` | Planned — not implemented, not verified |
| INV-09 | Every clip is `unpublished`. | CHECK; `Literal`; no status-changing endpoint | `backend/tests/db/test_constraints.py::test_inv09_status_check` | Planned — not implemented, not verified |
| INV-10 | A rejected upload leaves the current upload unchanged. | All validation before the transaction; atomic transaction | `tests/api/test_ac07_uploads.py::test_ac07_rejection_preserves_current_upload` | Planned — not implemented, not verified |
| INV-11 | A successful upload atomically replaces the previous one with a greater id. | Single transaction; AUTOINCREMENT | `tests/api/test_ac07_uploads.py::test_ac07_second_upload_replaces_with_new_id` | Planned — not implemented, not verified |
| INV-12 | No upload is stored unless its request carried `ownershipConfirmed=true`. | VR-01 step 1, before the body is read | `tests/api/test_ac07_uploads.py::test_ac07_ownership_not_confirmed_422_not_stored` | Planned — not implemented, not verified |
| INV-13 | Filename is NULL for recordings and nonblank for uploads. | CHECK; filename sanitizer | `backend/tests/db/test_constraints.py::test_inv13_filename_by_source` | Planned — not implemented, not verified |
| INV-14 | Recording duration is finite and ≥ 0, measured from decoded samples; recordings contain decodable audio. | VR-02 steps 4 and 6; CHECK | `tests/api/test_ac01_recordings.py::test_ac01_invalid_recording_422_reasons` | Planned — not implemented, not verified |
| INV-15 | Committed clips survive backend restarts. | File-backed SQLite; commit before response | `tests/api/test_ac01_ac07_persistence.py::test_ac01_ac07_clips_survive_uvicorn_restart` | Planned — not implemented, not verified |
| INV-16 | User ids are unique; display names are nonblank. | PK; CHECK; idempotent seed | `backend/tests/db/test_constraints.py::test_inv16_seed_idempotent` | Planned — not implemented, not verified |
| INV-17 | `source`, `status`, and column storage types hold only valid values. | `STRICT`; CHECKs | `backend/tests/db/test_constraints.py::test_inv17_invalid_source_and_types_rejected` | Planned — not implemented, not verified |
| INV-18 | A recording's MIME type is derived from its actual content and is one of `audio/webm`, `audio/ogg`, `audio/mp4`, `audio/wav`, `audio/mpeg`. | VR-02 steps 4, 5, 7; DB CHECK; `Literal` | `tests/api/test_ac01_recordings.py::test_ac01_mime_derived_from_content_not_header`, `::test_ac01_declared_mime_mismatch_rejected`; `backend/tests/db/test_constraints.py::test_inv18_recording_mime_check` | Planned — not implemented, not verified |
| VR-01 | Upload validation order: ownership, declared format, size, readable/nonempty, actual format and decodability, duration, persistence. | Ordered checks in `backend/app/api/uploads.py` | `tests/api/test_ac07_uploads.py::test_ac07_error_precedence` | Planned — not implemented, not verified |
| VR-02 | Recording validation order; S-7 restrictions not applied. | Ordered checks in `backend/app/api/recordings.py` | `tests/api/test_ac01_recordings.py::test_ac01_accepts_webm_and_longer_than_60s` | Planned — not implemented, not verified |

## Changes made for tests

Commit hash: 52ad0f8753f957180550c29e7e2c810e0574934a
Change 1: Added acceptence tests for the backend
Change 2: Fixed import issues and added requirements.txt

## 5. Deliverable 5a — Characterization Tests (S-1 / AC-01, S-7 / AC-07)

Characterization tests were written **before** any change to the data module. They record what the legacy code actually does as of tag `m2-submit`, whether that behavior is correct or not. Bugs and limitations they expose are documented below and are **not fixed**.

### 5.1 Module and functions characterized

| Module | Functions | Callers |
|---|---|---|
| `frontend/src/data/clips.ts` (S-7 temporary clip store, unchanged since `m2-submit`) | `getCurrentUser()`, `setUnpublishedClip(result, fileName)`, `getUnpublishedClip()`, `removeUnpublishedClip()` | `frontend/src/components/UploadClip.tsx` (all three store functions); `UploadedClipView.tsx` (type only) |

**Why this is the only module:** `clips.ts` is the only frontend module that reads or saves clip data. S-1 (`AudioRecorder.tsx` → `audio/recorder.ts`) keeps only the state of a capture in progress (stream, recorder, chunks) and hands the `RecordedClip` to React component state. It never stores or reads saved data, so S-1 has **no data module** in Milestone 2. Persisting recordings is new behavior, specified by `tests/api/`. `audio/upload.ts` (`uploadAudio`) validates input but stores nothing; the existing unit, property, rule and integration suites already cover it. No code in `frontend/src` uses `localStorage`, `sessionStorage`, `indexedDB`, or `fetch`.

Fixtures match the real types: `UploadResult = RecordedClip & { mimeType: NormalizedMimeType; status: "unpublished" }`, i.e. `{ audio: Blob, durationSeconds, mimeType, status }`. The store never decodes audio, so small in-browser `File`/`Blob` objects are used.

`getCurrentUser()`, `getUnpublishedClip()`, and `removeUnpublishedClip()` take no parameters. TypeScript rejects arguments to them at compile time, so "invalid arguments" do not apply at the type level. At runtime JavaScript ignores extra arguments (tests GU-4, GG-6, RM-6). These functions are characterized across empty, populated, replaced, and removed store states instead.

### 5.2 Observed behavior (all 38 tests pass against unmodified legacy code)

| Category | Observed current behavior (test IDs) |
|---|---|
| Normal | `getCurrentUser()` returns exactly `{ id: "user-1", displayName: "Demo User" }`. Each call returns a new, unfrozen copy, and mutating a copy does not affect later calls (GU-1–GU-3, GU-5). `setUnpublishedClip(result, "tone.wav")` returns `{ ...result, id: "clip-N", ownerId: "user-1", fileName }` with exactly 7 keys. Ids run sequentially from `clip-1`. The returned object is the stored object, a shallow copy of `result`; the input is not mutated, and `audio` is the same `File` reference with unchanged bytes (SU-1–SU-7). A second call replaces the first (SU-4, GG-3). `getUnpublishedClip()` returns the stored reference (GG-2, GG-4). `removeUnpublishedClip()` returns `undefined` and clears the store (RM-1). |
| Empty | `getUnpublishedClip()` is `null` on a fresh page (GG-1). Removing from an empty store, or repeatedly, does not throw (RM-2, RM-3). Empty `fileName ""`, a zero-byte `File`, and a zero-byte plain `Blob` are stored as-is (SU-8, SU-9). A page reload clears the store and restarts ids at `clip-1` (PL-1). |
| Invalid / malformed | Nothing is validated. `durationSeconds` of NaN, −1, 0, Infinity, 61 and 60.04 is stored verbatim (SU-10). MIME types `video/mp4`, `audio/webm` and `""` are stored (SU-11). A missing `status` leaves no `status` key, and `"published"` is stored (SU-12). A `fileName` that differs from `audio.name` is stored (SU-13). Non-string, null, undefined or omitted `fileName` is stored as given (SU-16). Unknown extra properties are copied through (SU-15). A `null`/`undefined`/missing `result` does not throw and stores a clip with only `id`, `ownerId`, `fileName` and no `audio` (SU-17). A string `result` spreads its characters as keys `"0"`, `"1"`, … (SU-18). Malformed calls still consume ids (SU-19). `id`/`ownerId`/`fileName` supplied inside `result` are overwritten by the store (SU-14). |
| Mutability | The store hands out its internal object. Mutating the value from `getUnpublishedClip()` or `setUnpublishedClip()` (including `ownerId` and `status`) changes what later calls return (GG-5). An already-held clip keeps its data after removal (RM-5). |
| Id generation | The counter is per page load and is not reset by removal: `clip-1`, remove, `clip-2` (RM-4). It restarts at `clip-1` after a reload (PL-1). |

### 5.3 Discovered bugs and limitations (documented, not fixed)

Classification is based on the original Milestone 2 design (`docs/design/S-7.md` §8 decisions 7, 8, 11, 14; `clips.ts` header comment) and on the observed results above.

| ID | Behavior | Classification | Basis |
|---|---|---|---|
| CH-01 | No validation of duration, MIME type, status, empty audio, or empty/non-string file name (SU-8–SU-12, SU-16) | **Intentional M2 design** | Validation belongs to `uploadAudio` (decisions 9–12); the store is the thin, replaceable seam (decision 8). The backend is planned to reject these (VR-01, INV-04/05/07/09/13). |
| CH-02 | `null`/`undefined`/non-object `result` accepted, storing a clip with no `audio` (SU-17, SU-18) | **Unintended limitation (latent bug)** | No decision covers it. The TypeScript signature prevents it only at compile time, and `UploadedClipView` would receive a clip without audio. |
| CH-03 | Internal stored object is exposed and mutable; caller mutations change the stored clip, including `ownerId` and `status` (GG-5) | **Unintended limitation** | No decision addresses it. Decision 14 requires the clip to keep status `"unpublished"`, and that is enforced only by caller discipline. |
| CH-04 | `fileName` is not checked against `audio.name` (SU-13) | **Unintended / unspecified** | Decision 14 says the original filename is displayed. The only caller passes `file.name`, so the gap is not reachable through the UI. |
| CH-05 | Extra properties on `result` are copied into the clip (SU-15) | **Unintended / unspecified** | A side effect of the object spread; no decision covers it. |
| CH-06 | `audio` is the same `File` reference as the input (SU-5) | **Intentional M2 design** | Decision 14: keep the original File without modifying or re-encoding it. |
| CH-07 | Single slot; a new clip replaces the previous one (SU-4, GG-3) | **Intentional M2 design** | Decision 11: only one unpublished clip; a successful upload replaces it. |
| CH-08 | Ids come from a per-page counter that removal does not reset and a reload does reset, so ids are not unique across page loads (RM-4, PL-1) | **Intentional M2 design** (counter: `clips.ts` comment "each clip gets a distinct id"; reload reset follows from decision 7) | Cross-reload uniqueness was never a requirement, because a refresh clears the clip (decision 7). |
| CH-09 | Caller-supplied `id`/`ownerId` are overwritten by the store (SU-14) | **Intentional M2 design** | Decision 8: the owner comes from the frontend data module's mock current user. |
| CH-10 | `getCurrentUser` returns a fresh, unfrozen copy of a frozen constant (GU-2, GU-3) | **Intentional M2 design** | Decision 8 (mock user). Copying protects the constant. |
| CH-11 | Synchronous API; browser memory only; cleared on refresh (PL-1) | **Intentional M2 design** | Decisions 7 and 8. Planned to change (AM-01, AM-02). |

The intended divergences after replacement are listed in `docs/backend-design.md` §8b and will be made only through an approved task.

**Deviation from the plan in `docs/backend-design.md` §8b:** §8b planned the characterization suite as an extra project inside `frontend/playwright.config.ts`, which would make `npm test` run it. It was instead added as a separate `frontend/playwright.characterization.config.ts`, so `npm test` and the existing config are unchanged. §8b was not edited. Adding the suite to the completion gate would require an approved `AGENTS.md` change.

### 5.4 Test configuration

- Specs live in root `tests/characterization/` and run in Chromium against Vite's module server (`await import("/src/data/clips.ts")` inside `page.evaluate`), like `frontend/tests/unit/upload.unit.spec.ts`.
- **Import resolution:** the spec imports `test`/`expect` relatively from the existing fixture `frontend/tests/coverage-test.ts`. That fixture's `@playwright/test` import resolves from `frontend/node_modules`, which is the instance the runner uses. Type imports from `frontend/src` are erased at transpile time. No dependency, duplicate `node_modules`, lockfile change, or env var was needed.
- **Isolation:** `beforeEach` navigates to `/` in a fresh browser context, so every test starts with an empty store and the counter at 1. The suite passes both fully parallel and with `--workers=1`.

### 5.5 Commands and actual results (2026-12-05)

| Command | Result |
|---|---|
| `cd frontend && npx playwright test -c playwright.characterization.config.ts --list` | exit 0, 38 tests in 1 file (import resolution confirmed) |
| `cd frontend && npx playwright test -c playwright.characterization.config.ts` | exit 0, **38 passed** (7.1 s) |
| `cd frontend && npx playwright test -c playwright.characterization.config.ts --workers=1` | exit 0, **38 passed** (8.4 s), confirming order independence |
| `cd frontend && npm test` | exit 0, **43 passed** (10.5 s); the count is unchanged because the new specs are outside `testDir` |
| `git diff --exit-code m2-submit -- frontend/src` | exit 0: no legacy application code changed (including `clips.ts`) |
| `git diff --exit-code m2-tests-locked -- frontend/tests/acceptance` | exit 0: locked acceptance tests unchanged |
| `git diff --exit-code HEAD -- tests/api` | exit 0: API acceptance tests unchanged |

**Not executed in 5a:** `python -m pytest tests/api`, `cd backend && python -m pytest`, `npm run test:coverage`, and the backend coverage command. The 75 API acceptance tests were **previously reported red in LEDGER Entry 52** (75 failed, because `backend/app/` does not exist). They were not re-run here, and this deliverable makes no claim about them. They cannot pass until the backend exists.

**No legacy application code was changed.** Deliverable 5a added only the characterization spec, its Playwright config, this section, the prompt record, and LEDGER Entry 53.

## 6. Deliverable 6c — Backend Mutation Score

- **Tool and configuration:** `mutmut` `3.10.0`, configured in `backend/pyproject.toml` (`[tool.mutmut]`). Targets the backend's logic (`app/audio_validation.py`, `app/db.py`, `app/errors.py`, `app/api/uploads.py`, `app/api/recordings.py`, `app/api/clips.py`, `app/api/system.py`) and excludes configuration, declarative schemas, app wiring, and package markers (`app/config.py`, `app/schemas.py`, `app/main.py`, `app/__init__.py`, `app/api/__init__.py`). Per-mutant test selection runs `tests/unit` and `tests/db` (excluding `tests/property` and the recursive `test_coverage_threshold.py` subprocess). Note that `mutmut` 3.10.0 only mutates non-decorated functions/methods, so `clips.py` and `system.py` (whose logic lives directly inside `@router`-decorated handlers) yielded 0 mutants; all 1,619 mutants come from the remaining 5 logic modules.
- **Mutation score (final, at `8cdbdc6`):** **`1256 / 1619 = 77.58%`** (`1,256` killed, `363` survived, `0` timeout, `0` suspicious, `0` no tests, `0` skipped; saved in `evidence/final/mutation-backend.txt`).
  - Initial run before `8cdbdc6`: `1224 / 1619 = 75.60%` (`395` survived). Adding 8 targeted tests in `backend/tests/unit/test_mutation_kills.py` (`8cdbdc6`) killed 32 additional mutants (`+1.98` percentage points).
  - Final breakdown by module: `app.api.recordings` `69/77` (`89.61%`), `app.audio_validation` `701/855` (`81.99%`), `app.db` `252/318` (`79.25%`), `app.errors` `111/145` (`76.55%`), `app.api.uploads` `123/224` (`54.91%`).

### Survivor Triage (10 Survivors)

| Mutant | What it changed | Resolution (killing test + commit SHA / reason) |
|---|---|---|
| `app.audio_validation.x_validate_upload_declared_format__mutmut_3` | `file_name.rfind(".")` -> `file_name.find(".")` | Killed by `backend/tests/unit/test_mutation_kills.py::test_validate_upload_declared_format_uses_last_dot` (`8cdbdc6`) |
| `app.audio_validation.x_sanitize_filename__mutmut_25` | `if len(name) > 255:` -> `if len(name) >= 255:` | Killed by `backend/tests/unit/test_mutation_kills.py::test_sanitize_filename_255_char_boundary` (`8cdbdc6`) |
| `app.audio_validation.x_check_decoders_available__mutmut_9` | `or not os.access(ffmpeg_path, os.X_OK)` -> `and not os.access(ffmpeg_path, os.X_OK)` | Killed by `backend/tests/unit/test_mutation_kills.py::test_check_decoders_available_rejects_when_only_ffmpeg_not_executable` (`8cdbdc6`) |
| `app.audio_validation.x_parse_recording_declared_mime__mutmut_28` | `_RECORDING_MIME_ALIASES.get(essence, essence)` -> `_RECORDING_MIME_ALIASES.get(None, essence)` | Killed by `backend/tests/unit/test_mutation_kills.py::test_parse_recording_declared_mime_normalizes_aliases` (`8cdbdc6`) |
| `app.db.x_replace_clip__mutmut_12` | `raise ApiError("STORAGE_FAILED", 500)` -> `501` | Killed by `backend/tests/unit/test_mutation_kills.py::test_replace_clip_sha256_mismatch_raises_500_storage_failed` (`8cdbdc6`) |
| `app.errors.x_http_exception_handler__mutmut_4` | `elif status >= 500:` -> `elif status > 500:` | Killed by `backend/tests/unit/test_mutation_kills.py::test_http_exception_500_maps_to_internal_error` (`8cdbdc6`) |
| `app.api.uploads.x__parse_upload_query_vr01_step0__mutmut_9` | Missing-`fileName` field error dict replaced with `None` | Killed by `backend/tests/unit/test_mutation_kills.py::test_upload_missing_filename_reports_query_field_detail` (`8cdbdc6`) |
| `app.api.recordings.x__read_bounded_body__mutmut_20` | `ApiError("FILE_TOO_LARGE", 413, ...)` -> `414` on oversized `Content-Length` | Killed by `backend/tests/unit/test_mutation_kills.py::test_recording_content_length_exceeding_limit_returns_413` (`8cdbdc6`) |
| `app.db.x_get_clip_audio__mutmut_11` | `row["audio"]` -> `row["AUDIO"]` | Equivalent: `sqlite3.Row` column-name lookups are case-insensitive. |
| `app.api.uploads.x__parse_bool_query__mutmut_13` | `return False, False` -> `return False, True` on invalid bool | Equivalent: callers discard the second tuple element and raise `VALIDATION_ERROR` whenever `valid_bool` is `False`. |

## 7. Traceability Matrix (S-1 / AC-1 and S-7 / AC-7)

Both stories pass independently in the frontend acceptance suite (against in-memory browser state) and in the backend `tests/api/` suite (75/75 green against FastAPI + SQLite). Frontend-to-backend integration (`docs/plans/backend-plan.md` Tasks 10–11) is not yet implemented, so no single commit currently makes either story pass end-to-end from the React UI through persistent SQLite storage.

| Evidence ID | Story ID | AC ID | Acceptance Test | API Test | End-to-End Passing Commit |
|---|---|---|---|---|---|
| `E-12, E-13` | `S-1` | `AC-1` | `frontend/tests/acceptance/ac-01-record.spec.ts::test_ac1_record_and_stop_displays_playback` | `tests/api/test_ac01_recordings.py::test_ac01_completed_recording_saved_and_playable` (19 cases in `test_ac01_recordings.py` + shared `tests/api/test_ac01_ac07_*.py` suites) | **Pending** (Tasks 10–11 frontend-to-backend integration not yet implemented). Layer passes: frontend `34f3d72` (over `6999bee`); backend API `86ed6be` (Task 4d-8b fixes at `a77573e`). |
| `E-8, E-16, A-4` | `S-7` | `AC-7` | `frontend/tests/acceptance/ac-07-upload.spec.ts::test_ac7_valid_audio_upload_displays_playback` | `tests/api/test_ac07_uploads.py::test_ac07_valid_upload_saved_and_playable_unpublished` (39 cases in `test_ac07_uploads.py` + shared `tests/api/test_ac01_ac07_*.py` suites) | **Pending** (Tasks 10–11 frontend-to-backend integration not yet implemented). Layer passes: frontend `a94bd7d`; backend API `86ed6be` (Task 4d-8b fixes at `a77573e`). |
