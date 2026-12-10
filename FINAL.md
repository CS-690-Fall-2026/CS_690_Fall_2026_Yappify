# Yappify — Final Milestone

## 1. Deliverable Index

| Deliverable | Paths / Tags |
|---|---|
| 1. Follow-up and scope | `FINAL.md` §3 (§3.4 decisions, §3.5 review record; §5 plan changes) |
| 2. Backend design | `docs/backend-design.md` (2a: §3; 2b: §4–§5; 2c: §7–§8), `FINAL.md` §4, `docs/openapi.json` (exported from `app.openapi()`, pinned by `backend/tests/unit/test_openapi_contract.py`) |
| 3. Architecture and ADRs | `docs/architecture.md`, `docs/architecture.png`, `docs/adr/0001-*.md`, `docs/adr/0002-*.md` |
| 4b. API acceptance tests | `tests/api/` (75 tests), `evidence/final/api-red.txt`, `FINAL.md` §5, tag `final-tests-locked` |
| 4c/4d. Plan and backend build | `docs/plans/backend-plan.md`, `prompts/final-4d-brief.txt`, `backend/app/`, `evidence/final/green.txt`, `evidence/final/review-backend.md` |
| 5a. Characterization tests | `tests/characterization/clips.characterization.spec.ts`, `frontend/playwright.characterization.config.ts`, `FINAL.md` §6.1 |
| 5b. Backend swap | `frontend/src/data/clips.ts`, `frontend/src/data/api.ts`, `frontend/src/components/{UploadClip,AudioRecorder}.tsx`, `tests/characterization/clips.characterization.spec.ts`, `evidence/final/characterization-after.txt`, `FINAL.md` §6.2 |
| 5c. Contract check | `evidence/final/contract-check.md`, `FINAL.md` §6.3 |
| 5d. Try the story end to end | `README.md`, `evidence/final/persistence-check.txt`, `evidence/final/screens/*.png`, `FINAL.md` §6.4 |
| 6. Test strength | `backend/pyproject.toml` (coverage gate, `[tool.mutmut]`), property tests, `evidence/final/coverage-{backend,frontend}.txt`, `evidence/final/mutation-backend.txt`, `FINAL.md` §7 |
| 8. Review catches | `FINAL.md` §8 |
| 9. Backup demo recording | `FINAL.md` §9 (none recorded) |

Demo Video: [google drive link](https://docs.google.com/videos/d/1hHNJrxXy2UQLfBkR4c4CBMWFfY6HB3ixSvaFliPkHV8/play?usp=sharing)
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

**Status: implemented and verified.** The tests named below exist and pass in the 75-test API suite and the backend suite (green at `8ecd927`); enforcement locations are the files already implemented.

| ID | Invariant | Planned enforcement | Planned verifying test | Status |
|---|---|---|---|---|
| INV-01 | Every clip has exactly one existing owner; the owner never comes from the request. | FK with `foreign_keys=ON`; service uses the server-side mock user | `backend/tests/db/test_constraints.py::test_inv01_fk_enforced`; `tests/api/test_ac01_ac07_basics.py::test_ac01_ac07_health_and_current_user` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-02 | At most one current upload per user. | `UNIQUE(owner_id, source)`; replace transaction | `backend/tests/db/test_constraints.py::test_inv02_unique_upload_slot` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-03 | At most one current recording per user; it coexists with the upload. | `UNIQUE(owner_id, source)` | `tests/api/test_ac01_recordings.py::test_ac01_new_recording_replaces_previous`; `tests/api/test_ac01_ac07_coexistence.py::test_ac01_ac07_recording_and_upload_coexist` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-04 | Uploads are MP3, WAV, or M4A with a normalized MIME type, and content matches the declared format. | VR-01 steps 2 and 5; DB CHECK; Pydantic `Literal` | `tests/api/test_ac07_uploads.py::test_ac07_accepts_mp3_wav_m4a_normalized_mime`, `::test_ac07_unsupported_declared_format_415`, `::test_ac07_invalid_audio_422_reasons` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-05 | Upload duration is finite, greater than 0 and at most 60 s, measured from decoded samples, unrounded. | VR-01 step 6; DB CHECK; Pydantic constraints | `tests/api/test_ac07_uploads.py::test_ac07_duration_limit_422_boundaries`, `::test_ac07_misleading_header_duration_uses_decoded_audio` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-06 | Uploads ≤ 20,971,520 bytes; recordings ≤ 52,428,800 bytes (OQ-7, approved 2026-12-06). | Streaming byte limit; DB CHECK | `tests/api/test_ac07_uploads.py::test_ac07_file_too_large_413`, `::test_ac07_exact_size_limit_accepted`; `tests/api/test_ac01_recordings.py::test_ac01_recording_too_large_413` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-07 | Audio is a nonempty BLOB and `byte_size` equals its length. | Nonempty check; `STRICT`; CHECK | `backend/tests/db/test_constraints.py::test_inv07_blob_type_and_size` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-08 | Stored and served bytes are identical to the received bytes. | SHA-256 verified on read-back before commit and before serving | `tests/api/test_ac01_ac07_audio.py::test_ac01_ac07_audio_bytes_roundtrip_identical`, `::test_ac01_ac07_stored_hash_mismatch_returns_500` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-09 | Every clip is `unpublished`. | CHECK; `Literal`; no status-changing endpoint | `backend/tests/db/test_constraints.py::test_inv09_status_check` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-10 | A rejected upload leaves the current upload unchanged. | All validation before the transaction; atomic transaction | `tests/api/test_ac07_uploads.py::test_ac07_rejection_preserves_current_upload` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-11 | A successful upload atomically replaces the previous one with a greater id. | Single transaction; AUTOINCREMENT | `tests/api/test_ac07_uploads.py::test_ac07_second_upload_replaces_with_new_id` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-12 | No upload is stored unless its request carried `ownershipConfirmed=true`. | VR-01 step 1, before the body is read | `tests/api/test_ac07_uploads.py::test_ac07_ownership_not_confirmed_422_not_stored` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-13 | Filename is NULL for recordings and nonblank for uploads. | CHECK; filename sanitizer | `backend/tests/db/test_constraints.py::test_inv13_filename_by_source` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-14 | Recording duration is finite and ≥ 0, measured from decoded samples; recordings contain decodable audio. | VR-02 steps 4 and 6; CHECK | `tests/api/test_ac01_recordings.py::test_ac01_invalid_recording_422_reasons` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-15 | Committed clips survive backend restarts. | File-backed SQLite; commit before response | `tests/api/test_ac01_ac07_persistence.py::test_ac01_ac07_clips_survive_uvicorn_restart` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-16 | User ids are unique; display names are nonblank. | PK; CHECK; idempotent seed | `backend/tests/db/test_constraints.py::test_inv16_seed_idempotent` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-17 | `source`, `status`, and column storage types hold only valid values. | `STRICT`; CHECKs | `backend/tests/db/test_constraints.py::test_inv17_invalid_source_and_types_rejected` | Verified by the named test (75/75 API green at `8ecd927`) |
| INV-18 | A recording's MIME type is derived from its actual content and is one of `audio/webm`, `audio/ogg`, `audio/mp4`, `audio/wav`, `audio/mpeg`. | VR-02 steps 4, 5, 7; DB CHECK; `Literal` | `tests/api/test_ac01_recordings.py::test_ac01_mime_derived_from_content_not_header`, `::test_ac01_declared_mime_mismatch_rejected`; `backend/tests/db/test_constraints.py::test_inv18_recording_mime_check` | Verified by the named test (75/75 API green at `8ecd927`) |
| VR-01 | Upload validation order: ownership, declared format, size, readable/nonempty, actual format and decodability, duration, persistence. | Ordered checks in `backend/app/api/uploads.py` | `tests/api/test_ac07_uploads.py::test_ac07_error_precedence` | Verified by the named test (75/75 API green at `8ecd927`) |
| VR-02 | Recording validation order; S-7 restrictions not applied. | Ordered checks in `backend/app/api/recordings.py` | `tests/api/test_ac01_recordings.py::test_ac01_accepts_webm_and_longer_than_60s` | Verified by the named test (75/75 API green at `8ecd927`) |

## 5. Changes to API Tests and Plan (4b, 4c)

**API acceptance tests (`tests/api/`, 75 tests), commit `52ad0f8`:**

1. **Expected values recomputed from the contract, not from code.** Every status, error `code`, and `details` payload was derived from `docs/backend-design.md` §4–§5, and the suite was run before any endpoint existed: 75 collected, 75 failed, saved as `evidence/final/api-red.txt`. Each failure was checked to be "endpoint missing", never a broken fixture or import.
2. **Collection repaired without touching a test's intent.** `tests/__init__.py` and `tests/api/__init__.py` were added so `from .conftest import …` resolves, and the pinned `requirements.txt` was committed, turning collection errors into the intended red run. Same commit; no assertion was weakened.

**Later changes to the same surfaces:**

- `fd36e0b` (5b) added the Playwright reset project and the second `webServer` so the locked acceptance specs run against the live API; the specs themselves are unchanged (`git diff final-tests-locked HEAD -- frontend/tests/acceptance` empty).
- `4f66283` scoped one decoder `BlockingIOError` injection in a backend edge test; it does not touch `tests/api/`.

**Plan (`docs/plans/backend-plan.md`), commits `5c27c9e` and `d678e14`:**

- The plan was committed for team review (`5c27c9e`) before any build commit.
- Team review produced one concrete change, recorded in `FINAL.md` §3.5: API documentation must be *verified*. Task 12 now requires `GET /docs` and `GET /openapi.json` to answer 200, a schema-completeness test, absence of the reset route from the schema, and a deterministic `docs/openapi.json` export.
- Plan question 1 (requirements location) was answered by moving `requirements.txt` to `backend/requirements.txt` (`d678e14`).

## 6. Characterization Findings and Contract Check Answers (5a–5d)

### 6.1 Deliverable 5a — Characterization Tests (S-1 / AC-01, S-7 / AC-07)

Characterization tests were written **before** any change to the data module. They record what the legacy code actually does as of tag `m2-submit`, whether that behavior is correct or not. Bugs and limitations they expose are documented below and are **not fixed**.

#### 6.1.1 Module and functions characterized

| Module | Functions | Callers |
|---|---|---|
| `frontend/src/data/clips.ts` (S-7 temporary clip store, unchanged since `m2-submit`) | `getCurrentUser()`, `setUnpublishedClip(result, fileName)`, `getUnpublishedClip()`, `removeUnpublishedClip()` | `frontend/src/components/UploadClip.tsx` (all three store functions); `UploadedClipView.tsx` (type only) |

**Why this is the only module:** `clips.ts` is the only frontend module that reads or saves clip data. S-1 (`AudioRecorder.tsx` → `audio/recorder.ts`) keeps only the state of a capture in progress (stream, recorder, chunks) and hands the `RecordedClip` to React component state. It never stores or reads saved data, so S-1 has **no data module** in Milestone 2. Persisting recordings is new behavior, specified by `tests/api/`. `audio/upload.ts` (`uploadAudio`) validates input but stores nothing; the existing unit, property, rule and integration suites already cover it. No code in `frontend/src` uses `localStorage`, `sessionStorage`, `indexedDB`, or `fetch`.

Fixtures match the real types: `UploadResult = RecordedClip & { mimeType: NormalizedMimeType; status: "unpublished" }`, i.e. `{ audio: Blob, durationSeconds, mimeType, status }`. The store never decodes audio, so small in-browser `File`/`Blob` objects are used.

`getCurrentUser()`, `getUnpublishedClip()`, and `removeUnpublishedClip()` take no parameters. TypeScript rejects arguments to them at compile time, so "invalid arguments" do not apply at the type level. At runtime JavaScript ignores extra arguments (tests GU-4, GG-6, RM-6). These functions are characterized across empty, populated, replaced, and removed store states instead.

#### 6.1.2 Observed behavior (all 38 tests pass against unmodified legacy code)

| Category | Observed current behavior (test IDs) |
|---|---|
| Normal | `getCurrentUser()` returns exactly `{ id: "user-1", displayName: "Demo User" }`. Each call returns a new, unfrozen copy, and mutating a copy does not affect later calls (GU-1–GU-3, GU-5). `setUnpublishedClip(result, "tone.wav")` returns `{ ...result, id: "clip-N", ownerId: "user-1", fileName }` with exactly 7 keys. Ids run sequentially from `clip-1`. The returned object is the stored object, a shallow copy of `result`; the input is not mutated, and `audio` is the same `File` reference with unchanged bytes (SU-1–SU-7). A second call replaces the first (SU-4, GG-3). `getUnpublishedClip()` returns the stored reference (GG-2, GG-4). `removeUnpublishedClip()` returns `undefined` and clears the store (RM-1). |
| Empty | `getUnpublishedClip()` is `null` on a fresh page (GG-1). Removing from an empty store, or repeatedly, does not throw (RM-2, RM-3). Empty `fileName ""`, a zero-byte `File`, and a zero-byte plain `Blob` are stored as-is (SU-8, SU-9). A page reload clears the store and restarts ids at `clip-1` (PL-1). |
| Invalid / malformed | Nothing is validated. `durationSeconds` of NaN, −1, 0, Infinity, 61 and 60.04 is stored verbatim (SU-10). MIME types `video/mp4`, `audio/webm` and `""` are stored (SU-11). A missing `status` leaves no `status` key, and `"published"` is stored (SU-12). A `fileName` that differs from `audio.name` is stored (SU-13). Non-string, null, undefined or omitted `fileName` is stored as given (SU-16). Unknown extra properties are copied through (SU-15). A `null`/`undefined`/missing `result` does not throw and stores a clip with only `id`, `ownerId`, `fileName` and no `audio` (SU-17). A string `result` spreads its characters as keys `"0"`, `"1"`, … (SU-18). Malformed calls still consume ids (SU-19). `id`/`ownerId`/`fileName` supplied inside `result` are overwritten by the store (SU-14). |
| Mutability | The store hands out its internal object. Mutating the value from `getUnpublishedClip()` or `setUnpublishedClip()` (including `ownerId` and `status`) changes what later calls return (GG-5). An already-held clip keeps its data after removal (RM-5). |
| Id generation | The counter is per page load and is not reset by removal: `clip-1`, remove, `clip-2` (RM-4). It restarts at `clip-1` after a reload (PL-1). |

#### 6.1.3 Discovered bugs and limitations (documented, not fixed)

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

#### 6.1.4 Test configuration

- Specs live in root `tests/characterization/` and run in Chromium against Vite's module server (`await import("/src/data/clips.ts")` inside `page.evaluate`), like `frontend/tests/unit/upload.unit.spec.ts`.
- **Import resolution:** the spec imports `test`/`expect` relatively from the existing fixture `frontend/tests/coverage-test.ts`. That fixture's `@playwright/test` import resolves from `frontend/node_modules`, which is the instance the runner uses. Type imports from `frontend/src` are erased at transpile time. No dependency, duplicate `node_modules`, lockfile change, or env var was needed.
- **Isolation:** `beforeEach` navigates to `/` in a fresh browser context, so every test starts with an empty store and the counter at 1. The suite passes both fully parallel and with `--workers=1`.

#### 6.1.5 Commands and actual results (2026-12-05)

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

### 6.2 Deliverable 5b — Backend Swap (S-1 / AC-01, S-7 / AC-07)

`frontend/src/data/clips.ts` no longer keeps clips in browser memory. It now uses the FastAPI backend (contract: `docs/backend-design.md`, unchanged). The four exported names stay. Callers, unlocked frontend tests, and the characterization suite were updated in the same change. Backend code, the API contract, `tests/api/`, and `frontend/tests/acceptance/` were not modified.

#### 6.2.1 Interface changes

| Export | Before (5a) | After (5b) | Endpoint(s) |
|---|---|---|---|
| `getCurrentUser()` | sync, mock copy | `Promise<CurrentUser>`; any failure → `UploadFailedError` | E2 |
| `setUnpublishedClip(result: UploadResult, fileName: string, options: UploadOptions)` | sync, stores the reference | `Promise<UnpublishedClip>`. `options` is required by the type; `options.ownershipConfirmed` is sent as `"true"` only when it is exactly `true`, otherwise `"false"`. Rejects a non-object `result`, a non-Blob `audio`, or a non-string `fileName` with `UploadFailedError` **before any request**. | baseline E4 → E3 → E8 |
| `getUnpublishedClip()` | sync reference | `Promise<UnpublishedClip \| null>`, a new object each call; 404 → `null` | E4 → E8 |
| `removeUnpublishedClip()` | sync | `Promise<void>`, idempotent | E5 |
| `saveRecordingClip(clip)` (new) | — | `Promise<SavedRecording>`, serialized queue (§6.2.3) | baseline E7 → E6 |
| `getCurrentRecordingClip()` (new) | — | `Promise<PersistedRecording \| null>` | E7 → E8 |

New error classes: `PlaybackUnavailableError`, `SaveOutcomeUnknownError`, `RecordingSaveError`, `RecordingSupersededError`, `RecordingLoadError`, `RecordingOutcomeUnknownError`. `frontend/src/data/api.ts` (new) holds the typed response models, `apiFetch` (three outcomes: success, `ApiRejectionError` with the error envelope, `OutcomeUnknownError` when no usable response arrives), the error-code → S-7 error-class mapping (`toUploadError`), and full byte comparison (`blobsHaveSameBytes`). Vite `server.proxy` and `preview.proxy` route `/api` to `YAPPIFY_API_URL` (default `http://127.0.0.1:8000`).

#### 6.2.2 Intended behavior changes

1. All data functions are asynchronous. `UploadClip.tsx` and `AudioRecorder.tsx` await them and show loading and saving states.
2. Uploads and recordings persist in SQLite and load again after a refresh (`Loading saved clip…`).
3. Ids come from the database (`clip-N`), increase monotonically, and never restart after a reload or removal (CH-08).
4. The server measures duration and derives the MIME type. The client's claims (`durationSeconds`, `mimeType`, `status`) are never sent. `status` is always `"unpublished"`.
5. `audio` is a new `Blob` fetched from E8 and holds exactly the original bytes (AM-07). It is not the input `File` (CH-06).
6. Server validation rejects empty file names (422), empty bodies (400), unsupported formats (415), undecodable audio (422), clips over 60 s (422), and unconfirmed ownership. Every rejection leaves the stored clip unchanged (INV-10).
7. Returned objects are copies; mutating them never changes stored data (CH-03).
8. A server rejection keeps the clip on screen and shows the S-7 message (`role="alert"`).
9. When E8 fails after a successful save, the UI shows "Your clip was saved, but its audio could not be loaded." with Retry and Remove. Local bytes are never substituted.
10. A network failure with no usable response is **reconciled**, not reported as success or failure (§6.2.3).
11. A recording is played locally right after Stop, then saved in the background: `Saving recording…`, then `Recording saved.` or "Recording not saved. You can still play it here." (D15: the local Blob is kept after saving; E8 is used after a reload).
12. Tests run against dedicated backend and Vite servers with a temporary database and `YAPPIFY_TEST_MODE=1`. Ports are 8001/5174 for `npm test` and 8002/5175 for characterization.

#### 6.2.3 Reconciliation and recording-save ordering (correction C3)

- **Before each write**, the module records the current clip number for the slot as a baseline.
- **If a write ends with no usable response:**
  - The save counts as **confirmed** only when the slot holds a clip id newer than the baseline **and** that clip's E8 bytes equal the local File or Blob byte for byte.
  - Removal counts as confirmed only when E4 returns 404.
  - **Otherwise the result is inconclusive.** The UI says "We couldn't confirm whether your upload was saved." (or "…your clip was removed.") with **Check again**. The last confirmed state stays visible. No definitive failure is reported.
- **Recording-save queue:**
  - At most one E6 request is in flight, and there is one pending slot. A newer recording replaces the pending one, which fails with `RecordingSupersededError` and is never sent.
  - **Unknown outcome:** the queue is **blocked**. Later recordings show "Not saved yet: waiting until the earlier recording is confirmed."
  - **Unblocking:** only `check()` unblocks the queue, and only once it **confirms** the earlier save. An inconclusive check leaves it blocked. The 5b draft had a "Continue without confirming" button and `release()`; both were removed in review against C3, because they would have let a newer save race an unconfirmed one.
- **Scope of the guarantee:** one tab, one page lifetime. There is no ordering across tabs or devices (D18). A page reload drops the in-memory queue; the server keeps whatever it committed last.
- **Tests:** `frontend/tests/integration/persistence.integration.spec.ts` covers these cases:
  - an aborted request that never reached the server stays unconfirmed;
  - a lost response after commit is reconciled as saved;
  - Check again confirms later;
  - an inconclusive check sends no newer recording (`posts === 1`);
  - a confirming check releases the queue (`posts === 2`).

#### 6.2.4 Test isolation

- **Launcher:** `frontend/scripts/test-backend.mjs` creates a temporary directory and sets `YAPPIFY_DB_PATH` and `YAPPIFY_TEST_MODE=1` **before** uvicorn imports `app.main`. It refuses any path under `backend/data/`, logs the ffmpeg, ffprobe and Python versions, and deletes its directory on exit.
- **Server settings:** `reuseExistingServer: false`, `workers: 1`.
- **Project chain:** `frontend/playwright.config.ts` runs `reset-ac01 → ac01 → reset-ac07 → ac07 → reset-rest → chromium`, so locked acceptance specs start from an empty database without being edited (D1).
- **Outstanding-request guard:** `frontend/tests/e2e-setup/reset.setup.ts` posts the reset (expects 204), then requires both slots to stay 404 for a **2 s quiet window**, resetting again if a late write lands (30 s deadline).
  - Why it is needed: during development, AC-01's background recording save was cut off by page close but still committed, and contaminated the next file.
  - Other resets: unlocked specs and every characterization test also reset in `beforeEach`.

#### 6.2.5 Characterization mapping (B1; legacy baseline `b9cd224`)

**Authorization and baseline:**
- **B1:** the student authorized modifying only `tests/characterization/clips.characterization.spec.ts` for 5b. No test was skipped, and no assertion was removed without an equal or stronger replacement.
- **B2:** `final-tests-locked` (`5efe650`) predates the suite, so the legacy baseline is commit `b9cd22438b29a788e8d78b764be765f2f0ddd32d`. No tag was moved.
- Every test title carries its category.
- Every invalid-input test seeds a valid clip, then asserts the exact error class **and** that the stored clip (id, name, SHA-256 of bytes) is unchanged.

Legend: **R** retained · **C** intentional change · **B** legacy bug now absent · **I** inapplicable, with a replacement. Results are from `evidence/final/characterization-after.txt`.

| ID | Cat. | 5b assertion | Result |
|---|---|---|---|
| GU-1 | R | Exactly `{id:"user-1", displayName:"Demo User"}` | pass |
| GU-2 | R | Equal but distinct objects | pass |
| GU-3 | R | Mutable copy; mutation doesn't leak | pass |
| GU-4 | R | Extra arguments ignored | pass |
| GU-5 | R | Same user in empty, populated and removed states | pass |
| SU-1 | C | 7 keys, `clip-N` id, `user-1`, `tone.wav`, 5.0 s, `audio/wav`, `unpublished`, Blob | pass |
| SU-2 | R | `ownerId` = current user | pass |
| SU-3 | C | Strictly increasing server ids | pass |
| SU-4 | R+C | Second upload replaces the first (id, name, bytes) | pass |
| SU-5 | C | New Blob with identical bytes (AM-07) | pass |
| SU-6 | C/I | New object; input not mutated; equals a later get, but a separate reference | pass |
| SU-7 | R+C | Later input mutation doesn't change the stored clip | pass |
| SU-8 | B | `""` → 422 → `UploadFailedError`; unchanged | pass |
| SU-9 | B | Zero-byte File and Blob declared `audio/wav` → 400 (C6); unchanged | pass |
| SU-10 | C+B | Claimed durations ignored (5.0 stored); real 61 s and 60.04 s → `DurationLimitError`; 60.00 s accepted | pass |
| SU-11 | C+B | Claimed MIME ignored (`audio/wav`); `clip.mp4`, and `audio/mpeg`-declared WAV → `UnsupportedFormatError` | pass |
| SU-12 | B | Status is always `unpublished` | pass |
| SU-13 | R | `fileName` argument wins; path components stripped | pass |
| SU-14 | R | `id`/`ownerId`/`fileName` inside `result` ignored | pass |
| SU-15 | B | No extra keys copied | pass |
| SU-16 | B | Non-string `fileName` → `UploadFailedError`, 0 requests | pass |
| SU-17 | B | null, undefined or missing `result` → `UploadFailedError`, 0 requests | pass |
| SU-18 | B | String or number `result` → `UploadFailedError`, 0 requests | pass |
| SU-19 | I | Malformed calls store nothing; the next valid id is greater | pass |
| GG-1 | R | `null` when empty | pass |
| GG-2 | C | Equal metadata, identical bytes, new object | pass |
| GG-3 | R | Replacement returned | pass |
| GG-4 | C | Equal but distinct objects | pass |
| GG-5 | B | Mutating a returned clip doesn't change storage | pass |
| GG-6 | R | Extra arguments ignored | pass |
| GG-7 | R | `null` after removal | pass |
| RM-1 | R | Resolves `undefined`; store empty | pass |
| RM-2 | R | Empty store resolves | pass |
| RM-3 | R | Repeated removal resolves | pass |
| RM-4 | R+C | Id sequence not reset by removal | pass |
| RM-5 | R | A held clip keeps its data and readable audio | pass |
| RM-6 | R | Extra arguments ignored; store cleared | pass |
| PL-1 | C | Reload keeps the clip (id, name, duration, bytes); ids keep increasing | pass |

New tests:

| ID | Assertion | Result |
|---|---|---|
| CR-1 | `ownershipConfirmed: false` → `OwnershipNotConfirmedError`; clip unchanged | pass |
| CR-2 | Undecodable `.wav` → `InvalidAudioError`; clip unchanged | pass |
| CR-3 | Recording saved with identical bytes, derived MIME and server duration | pass |
| CR-4 | A recording and an upload coexist; removing the upload keeps the recording | pass |
| CR-5 | Queued saves serialized; superseded save never sent; latest stored | pass |
| CR-6 | Recording survives a reload with identical bytes | pass |

**Outcomes of the §6.1.3 limitations:**
- **Resolved:** CH-01 (server validation), CH-02 (malformed input rejected before any request), CH-03 (copies returned), CH-05 (no extra keys).
- **Kept:** CH-04 (the `fileName` argument wins, per contract), CH-07 (single slot), CH-09 (server-assigned id and owner), CH-10 (mock user, now served by E2).
- **Changed:** CH-06 (the bytes are preserved but in a new Blob), CH-08 (database ids, unique across reloads), CH-11 (async and persistent).

**AGENTS.md conflict:** AGENTS.md still describes `tests/characterization/` as frozen at `final-tests-locked` and expected to fail where the replacement diverges. That is inaccurate after 5b: the tag never contained the suite, and the updated suite must pass. AGENTS.md was **not** edited in 5b. A separate, team-approved follow-up is recommended to record the `b9cd224` baseline and add the characterization run to the completion gate (D17).

#### 6.2.6 Commands and actual results (2026-12-07; local macOS, Python 3.13.2, Node v25.1.0, Playwright 1.65.0, FFmpeg/FFprobe 9.1)

| Command | Result |
|---|---|
| `cd frontend && npx playwright test -c playwright.characterization.config.ts` (run twice; the second run captured) | exit 0, **44 passed** (18.8 s; 18.6 s) → `evidence/final/characterization-after.txt` |
| `cd frontend && npm run build` | exit 0 |
| `cd frontend && npm test` | exit 0, **60 passed** (48.7 s): 43 previous, 3 reset setups, 14 persistence |
| `cd frontend && npm run test:coverage` | exit 0, 45 passed; S-7 story coverage lines 94.81 %, branches 92.14 %; `data/clips.ts` 91.62 % lines |
| `backend/.venv/bin/python -m pytest tests/api --collect-only -q` / run (temporary `YAPPIFY_DB_PATH` exported first) | 75 collected; exit 0, **75 passed**, 1 warning |
| `cd backend && .venv/bin/python -m pytest -q` (temporary DB) | 37 collected; exit 0, **37 passed**, 1 warning |
| `cd backend && .venv/bin/python -m pytest --cov=app --cov-report=term-missing` (temporary DB) | exit 0, 37 passed, TOTAL 84 % |
| `git diff --exit-code final-tests-locked -- tests/api frontend/tests/acceptance` | exit 0 |
| `git diff --exit-code m2-tests-locked -- frontend/tests/acceptance` | exit 0 |
| `git diff --exit-code HEAD -- backend docs AGENTS.md README.md .gitignore agent frontend/package.json frontend/package-lock.json` | exit 0 |
| `git diff --stat b9cd224 -- tests/characterization` | 1 file (the authorized spec) |
| `git diff --check` | exit 0 |
| Demo DB `backend/data/yappify.db` before and after | sha256 `08ff520b…a49693`, mtime 1796651594, 24576 bytes: unchanged |

The 1 warning in both pytest runs is the existing `StarletteDeprecationWarning` from `fastapi/testclient.py`.

**Not executed:** the manual browser walkthrough with a real microphone and a backend restart (the automated tests use Chromium's fake audio device). Runs on any other machine or OS.

**Coverage limitation (C5, for Deliverable 6):**
- `scripts/coverage.mjs` measures only `audio/constants.ts`, `audio/upload.ts`, `data/clips.ts`, and `utils/formatDuration.ts`.
- `data/api.ts`, `UploadClip.tsx` and `AudioRecorder.tsx` are exercised by tests but **not measured**.
- No coverage claim is made for them.

#### 6.2.7 Discrepancies (none blocks 5b; the contract was not changed)

| ID | Status | Note |
|---|---|---|
| D1 | Open (doc) | Design §9 says one reset is enough; 5b needs a per-file reset chain and a quiet window (§6.2.4). |
| D2 | Open (doc) | The test-mode `X-Test-Fault` header is implemented but not in the contract. The frontend never sends it. |
| D5–D7 | Open (doc) | 415 `details` for uploads, probe failure → `UNDECODABLE`, the zero-sample rule. The frontend maps every `INVALID_AUDIO` the same way. |
| D8 | Open (doc) | Recording 413/415 messages reuse S-7 text. The recorder shows its own message. |
| D15 | 5b decision | A recording keeps its local Blob after saving; E8 is used after a reload. |
| D16 | Open (doc) | §8a fixture list. |
| D17 | Open | The AGENTS.md completion gate omits the characterization run (§6.2.5). |
| D18 | Open | No cross-tab or cross-device ordering for recording saves. |
| D19 | Recorded | `final-tests-locked` predates the characterization suite; the baseline is `b9cd224`. |
| D20 | Outside 5b | §4 statuses are stale (backend now implemented); not edited here. |
| D21 | For Deliverable 7 | FFmpeg/FFprobe **9.1** is the verified working version. **8.0.1 was observed failing**: Opus packet-header parse errors on valid WebM caused 2 backend and 9 API failures. Versions between 8.0.1 and 9.1 are untested. A minimum version is not yet documented. |
| D22 | For Deliverable 7 | Ledger entries record Python 3.14.10 on another machine; this run used 3.13.2. |

#### 6.2.8 Remaining risks

| Risk | Detail |
|---|---|
| Recording confirmation message (minor UI) | When Check again confirms the latest recording, the "couldn't confirm" warning clears, but "Recording saved." is not shown, because `handleCheckSave` does not update the save state (`frontend/src/components/AudioRecorder.tsx:131-142`). The recording is saved correctly and newer saves proceed; only the status message is missing. |
| Two-second reset mitigation (tests) | The quiet window in `frontend/tests/e2e-setup/reset.setup.ts` is a timing heuristic: a stray request committing more than 2 s after the last write could still reach the next spec. If writes keep arriving, the setup fails after an overall 30 s deadline. It guards the locked AC-01/AC-07 boundaries and the start of the remaining group. Unlocked specs and characterization tests reset once in `beforeEach` with no quiet window. |
| Recording-save ordering scope | Ordering is guaranteed within one tab and one page lifetime only (D18). A save whose request never reached the server leaves the queue blocked until the page reloads (C3). |
| Toolchain | FFmpeg/FFprobe 8.0.1 failed WebM/Opus validation on macOS; 9.1 passed all backend and API tests. Intermediate versions remain unverified (D21). Python versions differ across machines (D22). |
| Coverage scope | `api.ts` and the two components are exercised but not measured (C5). |
| AGENTS.md | Still describes the characterization suite as frozen; a team-approved follow-up is recommended (§6.2.5, D17). |

### 6.3 Deliverable 5c — Contract Check (S-1 / AC-01, S-7 / AC-07)

The existing contract-checker agent compared the connected page and the backend with the API contract, `docs/backend-design.md`. Its report is saved unaltered as `evidence/final/contract-check.md`.

#### 6.3.1 How the check was run

| Item | Value |
|---|---|
| Agent | `.agents/agents/contract-checker/agent.md` (Task 4a; unchanged). Read-only tools only (`view_file`, `list_dir`, `find_by_name`, `grep_search`), `permissionMode: plan`. |
| Tool | Antigravity CLI (`agy`), invoked by Claude Code (`claude-opus-5-5`) with the student's approval |
| Command | `agy --agent contract-checker --mode plan --print-timeout 540s --output-format text -p "<brief>"`, from the repository root |
| Brief | Neutral scope only: the reviewed commit, S-1/AC-01 and S-7/AC-07, the page files (`App.tsx`, `AudioRecorder.tsx`, `UploadClip.tsx`, `UploadedClipView.tsx`, `clips.ts`, `api.ts`, `vite.config.ts`), `backend/app/`, and the contract. Known discrepancies were not mentioned. The verbatim brief is in `prompts/final-5c-contract-check.txt`. |
| Reviewed commit | `4f662835098cad3b3e87e92ff3849cc1eddcb717` |
| Result | Attempt 3, 2026-12-07T23:21:29Z: exit 0, empty stderr. Model not reported in the output. Attempts 1 and 2 failed Antigravity's account eligibility check before the agent started; the student then switched the CLI to a personal Google account. No substitute agent was used. |
| Evidence | `evidence/final/contract-check.md`, byte-identical to the agent's stdout (sha256 `6b1a98695d1e679c0d691a1221bb20af0d2cfcb222659fb32c6de8b6f7f8597e`) |

#### 6.3.2 Verdict and findings

**Verdict: PASS. Findings: none (`"findings": []`).**

No finding needed a fixed or rejected response, so there are no fix commits and no rejection reasons.

#### 6.3.3 Checking the PASS against known discrepancies

A pass from a model can miss things. We therefore compared the verdict with the backend/contract discrepancies already recorded as open in §6.2.7. This was a targeted check, not a second full contract review, and **none of the items below is an agent finding**.

| Item | Assessment | Resolution |
|---|---|---|
| **D2: `X-Test-Fault` middleware** | **A real discrepancy the checker missed.** `backend/app/main.py:18-22` installs a fault-injection middleware for the `X-Test-Fault` request header when `YAPPIFY_TEST_MODE=1`. `docs/backend-design.md` does not mention it, although it does document the other test-only addition, `POST /api/test/reset` (lines 209 and 418). It affects test mode only, and the page never sends the header. | **Flagged for team resolution** (not rejected). Either the team amends the contract to document the header next to the test reset route, or it records a decision that test-only middleware stays outside the contract. No backend or frontend code change is needed. The contract is changed only after the team decides (AGENTS.md). |
| D5: 415 `details` for uploads | Not a mismatch: the contract makes `details.reason` optional (`{ "reason"?: … }`, line 175), so `null` for uploads matches. | No action. |
| D6–D7: probe-failure reason, zero-sample rule | Wording or clarity items in the contract. Page, backend and contract do not disagree, and the page maps every `INVALID_AUDIO` the same way. | Stay open as documentation items (§6.2.7). |
| D8: recording 413 message | Not a mismatch. A recording over 50 MiB receives "Audio files must be 20 MB or smaller.", but this follows the contract's own rule that `message` reuses the frontend's text (§5). Page, backend and contract agree, and the recorder shows its own text. | Stays open as a contract-clarity item (§6.2.7). |

#### 6.3.4 Limitations

- **The review was static.** The agent stated that it only read files: it ran no commands or tests, and did not verify runtime behavior, OpenAPI generation (`/openapi.json`, `docs/openapi.json`), Vite proxy forwarding, FFmpeg/FFprobe execution, or Git metadata.
- **What the static review does not cover:** runtime behavior, persistence after a backend restart, and real-browser recording. Runtime contract behavior is covered separately by the 75 API acceptance tests and the 5b frontend suites (§6.2.6). The manual backend-restart and real-microphone checks listed in §6.2.6 remain **not executed**.
- **Scope:** the agent read some frontend files beyond the brief (`frontend/src/audio/*`, `frontend/src/utils/formatDuration.ts`). One run is recorded; repeated runs of a model may give different results.
- **Local paths in the evidence:** the report contains `file:///` links with local absolute paths. They were left unaltered.

### 6.4 Deliverable 5d — Try the Story End to End (S-1 / AC-01, S-7 / AC-07)

Both stories were run by hand in a real browser against the real backend, with a separate persistent SQLite database. The backend was then stopped and started again on the same database, and both clips were still there and played. Times below are UTC: the run took place on the evening of 2026-12-07, local time, which is 2026-12-08 UTC.

#### 6.4.1 Setup

| Item | Value |
|---|---|
| Database | `~/yappify-5d-demo/yappify-5d.db`, newly created outside the repository. Before any browser step it held 0 clips and only the seeded user `user-1` (Demo User), and `integrity_check` was ok. The original demo database `backend/data/yappify.db` was never used: its sha256 `08ff520b…a49693`, mtime 1796651594 and size 24576 were the same before and after. |
| Backend | `cd backend && env -u YAPPIFY_TEST_MODE YAPPIFY_DB_PATH=~/yappify-5d-demo/yappify-5d.db .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Run 1 was PID 83406 (started 00:02:22Z). There was no test mode: `POST /api/test/reset` returned 404. |
| Frontend | `cd frontend && env -u YAPPIFY_TEST_MODE YAPPIFY_API_URL=http://127.0.0.1:8000 npx vite --port 5173 --strictPort` (Vite 8.3.7, PID 83558), opened at `http://localhost:5173`. `/api/health` and `/api/users/me` both worked through Vite's forwarding. |
| Toolchain | Python 3.13.2 (`backend/.venv`), FFmpeg/FFprobe 9.1, Node.js v25.1.0, Chrome |

#### 6.4.2 Who did what

| Student (by hand, in Chrome) | Claude Code (in the terminal) |
|---|---|
| S-1: recorded with a real microphone (an iPhone connected to the Mac). The page showed "Duration: 6.4s" and "Recording saved.", and playback was audible. | Created the separate database. Started and checked both servers, including environment variables, process IDs, the empty database and the absent reset route. |
| S-7: converted the downloaded WebM recording to MP3 with FFmpeg 9.1, then uploaded `yappify-demo.mp3` with ownership confirmed. The page showed the name, "Duration: 0:06", a player, Unpublished and Remove, and playback was audible. | Ran the API and SQLite checks before and after the restart; stopped only the demo backend and restarted it on the same database; saved `evidence/final/persistence-check.txt`. |
| Reloaded Chrome after the restart, played both clips, and took the three screenshots. | Checked the screenshots' contents, format and checksums; moved them unaltered to `evidence/final/screens/`; ran the final checks. |

**Every write request in the backend log for run 1** (recorded unaltered in the evidence):
- 5 `POST /api/recordings`: the first returned 422, the other four returned 201 and each replaced the previous recording;
- `POST /api/uploads?fileName=tone.wav` returned 201;
- `DELETE /api/uploads/current` returned 204;
- `POST /api/uploads?fileName=yappify-demo.mp3` returned 201.

That is why the final ids are `clip-4` and `clip-6`. The reason for the 422 rejection was not captured, so it is not recorded here.

#### 6.4.3 Persistence results (`evidence/final/persistence-check.txt`)

| | S-1 recording | S-7 upload |
|---|---|---|
| id | `clip-4` | `clip-6` |
| source / MIME type | `recording` / `audio/webm` | `upload` / `audio/mpeg` |
| file name | (none) | `yappify-demo.mp3` |
| duration | 6.42 s | 6.42 s |
| bytes | 103,658 | 155,565 |
| audio SHA-256 | `fdc180380af7a9598b5a619497eca05ca6a927ebedf3dc392bc1d2092771355b` | `4541737e1ffedc09efe7054e4868bb94f9dbdc200793163bbbc7d1811ae21dd0` |
| createdAt | 2026-12-08T00:06:52.351592Z | 2026-12-08T00:41:57.848487Z |
| owner / status | `user-1` / `unpublished` | `user-1` / `unpublished` |

- **Before the restart: 21/21 checks passed.**
  - For each clip, the audio served by the API, `byteSize`, the database's `byte_size`, the database's `sha256` column, and the hash recomputed from the stored audio all agree.
  - The Content-Type matches the stored MIME type, and the metadata matches the database row.
  - The stored upload is **byte-identical to the student's `yappify-demo.mp3`** (same SHA-256, 155,565 bytes).
  - The database holds exactly 2 clips, and `integrity_check` is ok.
- **Restart:** PID 83406 was checked to be the demo backend (by its command line and `YAPPIFY_DB_PATH`), then stopped with `kill -TERM` at 00:46:48Z. It shut down cleanly; the background task reported exit code 144 after the signal. Port 8000 closed, and the frontend was not touched. Run 2 started at 00:47:13Z as PID 94416, with the same `YAPPIFY_DB_PATH` and no reset or reseed (`POST /api/test/reset` returned 404).
- **After the restart:** 21/21 checks passed again.
- **Comparison before vs after: 8/8 identical.** This covers the ids and every metadata field, the audio bytes, SHA-256 and Content-Type, every database column, the clip count, and the current user.
- The original microphone recording only ever existed in the browser, so the recording is checked by consistency (API, database, hash) and by its identical hash before and after the restart, not against a separate file.

#### 6.4.4 Screenshots after the restart (`evidence/final/screens/`)

The student took these manually in Chrome after the restart and a reload. They were moved unaltered from `evidence/screens/`, where they had been saved by mistake; the checksums are identical before and after the move. Each is a 2048×1010 RGBA PNG.

| File | sha256 | Shows |
|---|---|---|
| `01-after-restart-page.png` | `642387778b6eab9f37bca63003a3337d60eef4b9842ad6664c0880da2c5defac` | Both clips: the recording's Playback section with "Duration: 6.4s" and a 0:00/0:06 player; `yappify-demo.mp3`, "Duration: 0:06", a player, Unpublished, Remove |
| `02-ac1-recording-after-restart.png` | `8e9af5d390b46583cc8d621a262c58b69e4956c6a315fdb4f7455afb8fde92e9` | The same page with the recording player at 0:02/0:06 (playing after the restart) |
| `03-ac7-upload-after-restart.png` | `10ed07496b6124f581e77a64f397dc63df494881a8880decaf1fe0412394ab68` | The same page with the upload player at 0:02/0:06 (playing after the restart) |

The nine Milestone 2 screenshots in `evidence/screens/` are unchanged.

#### 6.4.5 README

The README's Prerequisites, Installation, "Run the application locally", "Try the story" and "Run tests" sections were rewritten for the backend-backed app, as authorized by the student (README.md is a protected file). Features, Project goals and Team are unchanged. The Milestone 2 screenshot description is kept under its own heading.

#### 6.4.6 Limitations and observations

- **Usability: WebM recordings cannot be uploaded.** Chrome records in WebM, and the upload feature accepts only MP3, WAV and M4A (S-7). To upload the recording, the student had to download it and convert it to MP3 with FFmpeg. The README documents this. No code or contract change was made.
- The screenshots capture the page area only; Chrome's address bar (and so the URL) is not visible. Screenshot 02 includes a sliver of the bookmarks bar at the top.
- The page shows the "Yappify" heading twice. This comes from the existing UI and was not changed in 5d.
- This was one manual run on one machine (macOS, Chrome, an iPhone as the microphone). Other browsers and operating systems were not tried.
- The manual checks listed as "not executed" in §6.2.6 (a real microphone, and a backend restart with persistence) were carried out here for S-1 and S-7. Uploading M4A files and real error states in the browser were not part of this run.

#### 6.4.7 Verification (2026-12-08 UTC)

| Command | Result |
|---|---|
| `cd frontend && npm test` | exit 0, 60 passed |
| `cd frontend && npx playwright test -c playwright.characterization.config.ts` | exit 0, 44 passed |
| `cd backend && .venv/bin/python -m pytest` (temporary `YAPPIFY_DB_PATH`) | exit 0, 63 passed |
| `backend/.venv/bin/python -m pytest tests/api` (temporary `YAPPIFY_DB_PATH`) | exit 0, 75 passed |

The test suites use their own temporary databases. The demo database still held its 2 clips after the suites ran.

**Whitespace normalization of the evidence (approved by the student, 2026-12-08):**
- **Why:** the first commit attempt failed `git diff --cached --check`. Line 229 of `evidence/final/persistence-check.txt` ended with one trailing space (`new backend env: YAPPIFY_DB_PATH=~/yappify-5d-demo/yappify-5d.db `).
- **Change:** only that single space was removed. Nothing else in the file changed.
- **Verification:** the original, minus the byte at offset 8185 (a space), is identical to the committed file. 442 lines both before and after; 15,024 → 15,023 bytes. `diff` shows only line 229.
- **Original kept:** a byte-identical copy of the original is kept outside the repository at `~/yappify-5d-demo/persistence-check.original.txt` (sha256 `176deeb0e2f9b5cbc328dbbaaed8dbcf12bd2c39dab47bce5e9d08d2cff05eb8`).
- **Committed file:** sha256 `5533856b5d8997c2f6a8392b4d13e2c00180b459c16280f525b85fc9cf80abd5`.
## 7. Test Strength and Traceability (6c, 6d)

- **Tool and configuration:** `mutmut` `3.10.0`, configured in `backend/pyproject.toml` (`[tool.mutmut]`). Targets the backend's logic (`app/audio_validation.py`, `app/db.py`, `app/errors.py`, `app/api/uploads.py`, `app/api/recordings.py`, `app/api/clips.py`, `app/api/system.py`) and excludes configuration, declarative schemas, app wiring, and package markers (`app/config.py`, `app/schemas.py`, `app/main.py`, `app/__init__.py`, `app/api/__init__.py`). Per-mutant test selection runs `tests/unit` and `tests/db` (excluding `tests/property` and the recursive `test_coverage_threshold.py` subprocess). Note that `mutmut` 3.10.0 only mutates non-decorated functions/methods, so `clips.py` and `system.py` (whose logic lives directly inside `@router`-decorated handlers) yielded 0 mutants; all 1,619 mutants come from the remaining 5 logic modules.
- **Mutation score (final, at `8cdbdc6`):** **`1256 / 1619 = 77.58%`** (`1,256` killed, `363` survived, `0` timeout, `0` suspicious, `0` no tests, `0` skipped; saved in `evidence/final/mutation-backend.txt`).
  - Initial run before `8cdbdc6`: `1224 / 1619 = 75.60%` (`395` survived). Adding 8 targeted tests in `backend/tests/unit/test_mutation_kills.py` (`8cdbdc6`) killed 32 additional mutants (`+1.98` percentage points).
  - Final breakdown by module: `app.api.recordings` `69/77` (`89.61%`), `app.audio_validation` `701/855` (`81.99%`), `app.db` `252/318` (`79.25%`), `app.errors` `111/145` (`76.55%`), `app.api.uploads` `123/224` (`54.91%`).

### 7.1 Survivor Triage (10 Survivors)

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

### 7.2 Traceability Matrix (S-1 / AC-1 and S-7 / AC-7)

Both stories now pass end to end: the React page calls the FastAPI backend, audio is stored as SQLite BLOBs, and 5d verified that the data survives a backend restart. The integration landed in `fd36e0b` (5b) and was verified live in `8ecd927` (5d); `tests/api/` remains 75/75 green at `a77573e`. Evidence: `evidence/final/persistence-check.txt`, `evidence/final/screens/`, `evidence/final/characterization-after.txt`, `evidence/final/contract-check.md`.

| Evidence ID | Story ID | AC ID | Acceptance Test | API Test | End-to-End Passing Commit |
|---|---|---|---|---|---|
| `E-12, E-13` | `S-1` | `AC-1` | `frontend/tests/acceptance/ac-01-record.spec.ts::test_ac1_record_and_stop_displays_playback` | `tests/api/test_ac01_recordings.py::test_ac01_completed_recording_saved_and_playable` (19 cases in `test_ac01_recordings.py` + shared `tests/api/test_ac01_ac07_*.py` suites) | `fd36e0b` (page→API integration), verified end to end at `8ecd927` (record, restart backend, reload, clip still plays). |
| `E-8, E-16, A-4` | `S-7` | `AC-7` | `frontend/tests/acceptance/ac-07-upload.spec.ts::test_ac7_valid_audio_upload_displays_playback` | `tests/api/test_ac07_uploads.py::test_ac07_valid_upload_saved_and_playable_unpublished` (39 cases in `test_ac07_uploads.py` + shared `tests/api/test_ac01_ac07_*.py` suites) | `fd36e0b` (page→API integration), verified end to end at `8ecd927` (upload, restart backend, reload, clip still plays). |

## 8. Review Catches

**Catch 1 — ledger Entry 48 (Deliverables 3a–3b, 2026-12-01).** The agent wrote `architecture.md` into `frontend/docs/` and recorded that path in its ledger entry and evidence line. I caught it by comparing the entry against `git show --stat 3e38aec`, which showed `docs/architecture.md` and `docs/architecture.png` at the root. Had it stood, the Deliverable Index of this file and the handout's turn-in path would have pointed at a file the grader cannot find, costing Deliverable 3 outright.

**Catch 2 — ledger Entry 64 (4d reviewer pass, 2026-12-06).** The agent's backend treated a present-but-malformed `Content-Type` (`;codecs=opus`, whitespace-only) as "no declaration", so VR-01 step 2 and VR-02 step 1 answered as if the header were absent, and its temp-file helper leaked the file when `write` failed. I commissioned the reviewer subagent over `backend/app/**` against the contract, confirmed each finding by reading the two functions, and had them fixed in `a77573e` with four regression tests. Had they stood, any client sending a junk media type could bypass the declared-format rule, and a disk-full error would leave uploaded audio on disk.

**Catch 3 — ledger Entries 73 and 77 (ledger repair, 2026-12-07/08).** A teammate's Deliverable 6 entries arrived with two headings both numbered `Entry 69` and four commit fields reading "Not committed (working tree)". I caught it with `grep -n "^## Entry"` and `git log --stat`, then rebased the repair onto the newer 5b–5d history, renumbered 65–77 uniquely, backfilled the real SHAs, and fixed three prose cross-references that pointed at the old numbers. Had it stood, Deliverable 8's requirement that every AI-assisted commit be named by SHA in an entry would have had duplicate, unverifiable entries.

## 9. Backup Demo Recording

No backup demo recording was made; there is no link to record.


---

## 11. Surface v2 — teammate branch integration (2026-12-10)

PR #1 (`yappify-ben-updates`) replaced the API identity model and the entire frontend
(tabbed app: Home, Feed, Swipe, Upload, My Clips, Search, Profiles; accounts via `X-User-Id`;
comments, likes, follows; published multi-clip uploads). It was integrated on
`integration/ben-ui` and merged into `main`.

What changed for the graded artifacts:

- **`tests/api/`** — contract v2 documented in `docs/backend-design.md` §11. Exactly two
  assertions changed (`ownerId` is an integer; E2 body and the seeded `users` row). 75/75 green.
  The v1 tag `final-tests-locked` is not moved; a new `api-tests-v2` tag marks this state.
- **AC-1 / AC-7 acceptance specs** — assertions preserved, navigation updated to the tabbed,
  account-based app. AC-7 asserts publishing instead of the retired "unpublished" staging state.
- **Restored after the branch deleted them** — both acceptance specs, `playwright.config.ts`
  acceptance projects, and the committed-OpenAPI drift pin.
- **Retired** — `upload-rules.spec.ts` and `persistence.integration.spec.ts` (M2 scaffolding for
  the retired single-page data module; superseded by the branch's new-UI E2E spec).
- **Characterization suite** — diverges on 9 of 44 cases because the legacy `clips.ts` was
  replaced; it is outside `npm test` and remains the recorded divergence baseline.
