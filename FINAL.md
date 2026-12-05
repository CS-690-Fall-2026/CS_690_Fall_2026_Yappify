# Yappify — Final Milestone

## 1. Deliverable Index

| Deliverable | Paths / Tags |
|---|---|
| 1. Follow-up and scope | `FINAL.md` §3 (§3.4: proposed backend design decisions) |
| 2. Backend design | `docs/backend-design.md` (2a: §3; 2b: §4–§5; 2c: §7–§8), `FINAL.md` §4, `docs/openapi.json` (pending implementation) |
| 3. Backend design | `docs/architecture.md`|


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

### 3.4 Backend Design Decisions (Proposed — Pending Team Approval)

These are new design proposals for the final milestone, separate from the unfinished Milestone 2 work in §3.2. They were drafted with AI assistance and revised by the student reviewer; **none has been approved by the team yet**. Full details are in `docs/backend-design.md` §1–§2.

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

Proposed amendments to earlier decisions (supersede only after team approval; `docs/design/S-1.md` and `docs/design/S-7.md` are not yet edited):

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

Protected files that will need separate authorization before implementation: `AGENTS.md`, `README.md`, `.gitignore` (see `docs/backend-design.md` §2).

## 4. Invariant Table

**Status: planned and unverified.** No invariant below is implemented or tested yet. Enforcement locations and tests are plans from `docs/backend-design.md` §8; actual enforcement locations and test results will be added only after test-first implementation.

| ID | Invariant | Planned enforcement | Planned verifying test | Status |
|---|---|---|---|---|
| INV-01 | Every clip has exactly one existing owner; the owner never comes from the request. | FK with `foreign_keys=ON`; service uses the server-side mock user | `backend/tests/db/test_constraints.py::test_inv01_fk_enforced`; `tests/api/test_ac01_ac07_basics.py::test_ac01_ac07_health_and_current_user` | Planned — not implemented, not verified |
| INV-02 | At most one current upload per user. | `UNIQUE(owner_id, source)`; replace transaction | `backend/tests/db/test_constraints.py::test_inv02_unique_upload_slot` | Planned — not implemented, not verified |
| INV-03 | At most one current recording per user; it coexists with the upload. | `UNIQUE(owner_id, source)` | `tests/api/test_ac01_recordings.py::test_ac01_new_recording_replaces_previous`; `tests/api/test_ac01_ac07_coexistence.py::test_ac01_ac07_recording_and_upload_coexist` | Planned — not implemented, not verified |
| INV-04 | Uploads are MP3, WAV, or M4A with a normalized MIME type, and content matches the declared format. | VR-01 steps 2 and 5; DB CHECK; Pydantic `Literal` | `tests/api/test_ac07_uploads.py::test_ac07_accepts_mp3_wav_m4a_normalized_mime`, `::test_ac07_unsupported_declared_format_415`, `::test_ac07_invalid_audio_422_reasons` | Planned — not implemented, not verified |
| INV-05 | Upload duration is finite, greater than 0 and at most 60 s, measured from decoded samples, unrounded. | VR-01 step 6; DB CHECK; Pydantic constraints | `tests/api/test_ac07_uploads.py::test_ac07_duration_limit_422_boundaries`, `::test_ac07_misleading_header_duration_uses_decoded_audio` | Planned — not implemented, not verified |
| INV-06 | Uploads ≤ 20,971,520 bytes; recordings ≤ 52,428,800 bytes (pending OQ-7). | Streaming byte limit; DB CHECK | `tests/api/test_ac07_uploads.py::test_ac07_file_too_large_413`, `::test_ac07_exact_size_limit_accepted`; `tests/api/test_ac01_recordings.py::test_ac01_recording_too_large_413` | Planned — not implemented, not verified |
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