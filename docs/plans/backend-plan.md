Yappify Backend Implementation Plan (Draft for Team Review)

Goal Description

Implement the persistent Python/FastAPI backend for Yappify stories S-1 (AC-1: Record an Audio Clip) and S-7 (AC-7: Upload Existing Audio) and connect the existing React/Vite frontend (frontend/) to it, replacing browser-only memory storage (frontend/src/data/clips.ts and AudioRecorder.tsx local-only state) with SQLite persistence and server-side FFmpeg/FFprobe audio verification per docs/backend-design.md, docs/adr/0001-audio-and-metadata-storage.md, and docs/adr/0002-upload-validation-enforcement.md.

Currently:

• All 43 Playwright frontend tests pass (cd frontend && npm test).
• All 75 black-box API acceptance tests in tests/api/ collect cleanly and fail (75 failed) because backend/app/ does not exist yet.
• Per the workflow requirement, this plan is submitted for team review first; any team corrections and rationale will be recorded in FINAL.md, and the finalized plan will be committed as docs/plans/backend-plan.md before the first build commit.
──────
User Review Required

│ Important
│ Team Decisions (approved 2026-12-06): OQ-1–OQ-12 and AM-01–AM-11
│ docs/backend-design.md §1–§2 and FINAL.md §3.4 record the following as team-approved; ratification lines are in docs/design/S-1.md and docs/design/S-7.md:
│
│ • OQ-1 / AM-09: No max recording duration; only completed recordings submitted.
│ • OQ-2 / AM-04: Server-measured duration from decoded samples (unrounded Fraction) is authoritative.
│ • OQ-3 / AM-05: Network, server, storage, and decoder-unavailable failures map to UploadFailedError on the frontend.
│ • OQ-4 / AM-06: Ownership confirmation enforced on every upload request, never stored.
│ • OQ-5 / AM-10: One current recording + one current upload per user (coexisting, unpublished, recording deletion out of scope).
│ • OQ-6 / OQ-7 / AM-10 / AM-11: Server validates recorded audio (MIME derived from container, UNSUPPORTED_CONTAINER, ≥ 0 s with > 0 decodable samples, 52,428,
│ 800-byte / 50 MiB limit, 120 s decode timeout).
│ • OQ-9 / OQ-10: Raw binary upload/recording bodies (no multipart); HTTP Range deferred (200 full bytes).
│ • OQ-11: Local recording playback preserved if saving to backend fails, with a separate "not saved" message.
│ • OQ-12 / AM-02: Backend owns mock user user-1 (Demo User).

│ Warning
│ Protected Files & Test-Mode Hooks Requiring Explicit Approval
│
│ • Protected files (AGENTS.md):
│ • Create/update .gitignore (currently missing at repo root) to ignore backend/data/, _.db, _.db-wal, _.db-shm, backend/.venv/, **pycache**/, .pytest_cache/
│ before creating any database files.
│ • Update AGENTS.md (only if approved): lock tests/api/ and tests/characterization/ under acceptance-test immutability once final-tests-locked is tagged,
│ and include tests/characterization/ in the completion gate.
│ • Update README.md (only if approved): restore verified backend install/run/test commands and ffmpeg/ffprobe prerequisites.
│ • Test-only hooks required by tests/api/ and Playwright isolation (docs/backend-design.md §9):
│ • YAPPIFY_TEST_MODE=1 enables POST /api/test/reset (excluded from OpenAPI) and X-Test-Fault: storage_failed | internal_error headers used by
│ tests/api/test_ac01_ac07_errors.py.
│ • YAPPIFY_DECODE_TIMEOUT_SECONDS (optional env override) used by test_ac01_ac07_decode_timeout_422.
│ • Locked acceptance tests (frontend/tests/acceptance/ac-_.spec.ts) and tests/api/test\_\*.py: Will not be modified.

Open Questions

1. requirements.txt location: Currently requirements.txt sits at the repo root and backend/.venv/ is not present on disk, whereas AGENTS.md and docs/backend-design.md §6 reference backend/requirements.txt. Should Task 2 move/copy requirements.txt to backend/requirements.txt and recreate backend/.venv?

Resolved (team review, 2026-12-06): yes. Task 2 moves `requirements.txt` to `backend/requirements.txt`; `backend/.venv` was created and verified with the pinned set on 2026-12-06.
2. Existing synchronous frontend unit/integration/property tests: Making getCurrentUser, setUnpublishedClip, getUnpublishedClip, and removeUnpublishedClip in frontend/src/data/clips.ts asynchronous (Promise<...>) will break the unlocked synchronous callers in frontend/tests/unit/, frontend/tests/integration/, and frontend/tests/property/. Confirm proceeding with the planned two-step sequence: (a) add tests/characterization/clips.characterization.spec.ts green against synchronous clips.ts first, then (b) update clips.ts and those unlocked frontend test suites to async/await + backend/API-backed mocks or live test server.

Resolved (team review, 2026-12-06): proceed with the two-step sequence as planned; 5a is complete and step (b) stays in Task 10–11 scope.
3. Team-review correction for FINAL.md: Please share any corrections or adjustments you want applied to this plan as part of the team review so we can record the exact change(s) and rationale in FINAL.md before committing docs/plans/backend-plan.md.

Resolved (team review, 2026-12-06): a team member required API documentation to be verified as part of this plan. Task 12 now requires `GET /docs` and `GET /openapi.json` to answer 200, a schema-completeness test (`backend/tests/unit/test_openapi_contract.py`), the absence of the reset route from the schema, and a deterministic `docs/openapi.json` export. Rationale and evidence are recorded in `FINAL.md` §3.5.
   ──────
4. How

1.1 Architecture & Request Flow

┌──────────────────────────────────────────────────────────┐ ┌──────┐ ┌─────────────────────────────────────────┐ ┌────────────────────────────────────────┐ ┌────────────────────────────────────────────┐
│ │ │ │ │ │ │ │ │ │
│ React UI (AudioRecorder / UploadClip / UploadedClipView) ├─"start/stop─recording,─uploadAudio()"─►│ Data ├─"fetch('/api/...')"─►│ Vite Dev Proxy (/api -> 127.0.0.1:8000) ├──►│ API ├─"VR-01─/─VR-02"─►│ Audio Validator (ffprobe + ffmpeg -xerror) │
│ │ │ │ │ │ │ │ │ │
└──────────────────────────────────────────────────────────┘ └──────┘ └─────────────────────────────────────────┘ └────────────────────┬───────────────────┘ └────────────────────────────────────────────┘
│
"BEGIN IMMEDIATE +│SHA-256 read-back"
┌──────────────────────────────────────────────────────────┐ │ ┌────────────────────────────────────────────┐
│ │ │ │ │
│ Data["frontend/src/data/clips.ts │ └─────────────────────────────────────►│ SQLite STRICT DB (backend/data/yappify.db) │
│ │ │ │
└──────────────────────────────────────────────────────────┘ └────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│ │
│ api.ts"] │
│ │
└──────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│ │
│ API["FastAPI (backend/app/main.py │
│ │
└──────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────┐
│ │
│ api/\*)"] │
│ │
└──────────────────────────────────────────────────────────┘

1.2 Files

Backend (backend/)

File │ Action │ Task │ Purpose
──────────────────────────────────────────────────┼─────────────┼──────────────┼────────────────────────────────────────────────────────────────────────────────
backend/requirements.txt │ move/create │ Task 2 │ Move root requirements.txt to documented backend/requirements.txt path and
│ │ │ verify backend/.venv
backend/app/**init**.py │ create │ Task 2 │ Package marker
backend/app/config.py │ create │ Task 2 │ Env settings (YAPPIFY_DB_PATH, YAPPIFY_TEST_MODE,
│ │ │ YAPPIFY_DECODE_TIMEOUT_SECONDS, YAPPIFY_PROBE_TIMEOUT_SECONDS), byte/duration
│ │ │ limits
backend/app/schemas.py │ create │ Task 2 │ Pydantic v2 CamelModel, ErrorCode, ErrorResponse, HealthResponse,
│ │ │ CurrentUserResponse, UploadClipResponse, RecordingClipResponse, UploadQuery
backend/app/errors.py │ create │ Task 2 │ ApiError exception, exact frontend error message map, FastAPI handlers for
│ │ │ ApiError, HTTPException, RequestValidationError, sqlite3.Error, and unhandled
│ │ │ Exception
backend/app/db.py │ create │ Task 3 │ SQLite 3.37+ version check, PRAGMA foreign_keys=ON, PRAGMA journal_mode=WAL,
│ │ │ STRICT schema (users, clips), idempotent 'user-1' seed, parse_clip_id, atomic
│ │ │ BEGIN IMMEDIATE clip replace/read/delete with SHA-256 verification
backend/app/audio_validation.py │ create │ Task 4 │ ProbedAudio, ValidatedAudio, check_decoders_available(), ffprobe metadata
│ │ │ probe, ffmpeg -xerror strict decode to s16le + Fraction duration, container-
│ │ │ to-MIME mapping (VR-01 steps 2/5/6, VR-02 steps 1/4/5/6)
backend/app/api/**init**.py │ create │ Task 5 │ Router package
backend/app/api/system.py │ create │ Task 5 │ E1 GET /api/health, E2 GET /api/users/me, and test-only POST /api/test/reset
│ │ │ (when YAPPIFY_TEST_MODE=1)
backend/app/api/uploads.py │ create │ Task 6 │ E3 POST /api/uploads, E4 GET /api/uploads/current, E5 DELETE
│ │ │ /api/uploads/current enforcing VR-01
backend/app/api/recordings.py │ create │ Task 7 │ E6 POST /api/recordings, E7 GET /api/recordings/current enforcing VR-02
backend/app/api/clips.py │ create │ Task 8 │ E8 GET /api/clips/{clipId}/audio (parse_clip_id, SHA-256 re-hash before
│ │ │ serving, Cache-Control: no-store, no 206/416)
backend/app/main.py │ create │ Task 2 / 5–8 │ create_app() + app, lifespan DB init, exception handlers, X-Test-Fault test-
│ │ │ mode hook, router registration
backend/tests/unit/test_validators.py │ create │ Task 4 │ Unit tests for parse_clip_id, filename sanitization, MIME normalization,
│ │ │ Fraction duration math
backend/tests/db/test_constraints.py │ create │ Task 3 │ SQLite STRICT/CHECK/FK/UNIQUE constraint tests (INV-01, INV-02, INV-07, INV-
│ │ │ 09, INV-13, INV-16, INV-17, INV-18)
backend/tests/property/test_upload_properties.py │ create │ Task 6 │ Hypothesis property tests: failed uploads never mutate stored row; accepted
│ │ │ uploads always satisfy (0, 60] (INV-05, INV-10)

Plan, Repo Config, Characterization & Frontend Integration

File │ Action │ Task │ Purpose
────────────────────────────────────────────────────────────┼───────────────────┼─────────────┼─────────────────────────────────────────────────────────────────
docs/plans/backend-plan.md │ create │ Task 1 │ Committed, team-reviewed backend plan (before first build
│ │ │ commit)
FINAL.md │ modify │ Task 1 / 12 │ Record team-review plan change(s) & rationale; update §4
│ │ │ invariant statuses once verified
.gitignore │ create (approval) │ Task 2 │ Ignore backend/data/, _.db_, backend/.venv/, **pycache**/,
│ │ │ .pytest_cache/
tests/characterization/clips.characterization.spec.ts │ create │ Task 9 │ Characterize current synchronous clips.ts behavior before
│ │ │ replacing with async API calls
tests/characterization/test_upload_verdict_parity.py │ create │ Task 9 │ Compare POST /api/uploads verdicts vs uploadAudio across shared
│ │ │ fixtures
frontend/src/data/api.ts │ create │ Task 10 │ Typed API client (ApiErrorBody, fetchApi, uploadClipApi,
│ │ │ saveRecordingApi, getCurrentUploadApi, getCurrentRecordingApi,
│ │ │ deleteCurrentUploadApi, fetchClipBlob, getCurrentUserApi)
frontend/src/data/clips.ts │ modify │ Task 10 │ Keep exported symbol names (CurrentUser, UnpublishedClip,
│ │ │ getCurrentUser, setUnpublishedClip, getUnpublishedClip,
│ │ │ removeUnpublishedClip, plus recording persistence helpers);
│ │ │ make async backed by /api/_
frontend/src/audio/upload.ts │ modify │ Task 10 │ Keep fast browser pre-checks (uploadAudio); map HTTP/API
│ │ │ ErrorCode responses to UploadError subclasses
│ │ │ (OwnershipNotConfirmedError, UnsupportedFormatError,
│ │ │ FileSizeLimitError, InvalidAudioError, DurationLimitError,
│ │ │ UploadFailedError)
frontend/src/components/UploadClip.tsx │ modify │ Task 10 │ Hydrate current upload on mount via getUnpublishedClip(), await
│ │ │ setUnpublishedClip/removeUnpublishedClip, persist across
│ │ │ refreshes
frontend/src/components/AudioRecorder.tsx │ modify │ Task 10 │ Hydrate current recording on mount, POST /api/recordings on
│ │ │ stop, preserve local playback on save failure with a separate
│ │ │ "not saved" notice (OQ-11, AM-10), keep audioRef/Play
│ │ │ button/blob URL (AC-1)
frontend/vite.config.ts │ modify │ Task 10 │ Proxy /api to http://127.0.0.1:8000 (or YAPPIFY_API_URL)
frontend/playwright.config.ts │ modify │ Task 11 │ Sequential execution (fullyParallel: false, workers: 1), second
│ │ │ webServer running uvicorn app.main:app with temp
│ │ │ YAPPIFY_DB_PATH + YAPPIFY_TEST_MODE=1, reset setup project +
│ │ │ characterization project
frontend/tests/e2e-setup/reset.setup.ts │ create │ Task 11 │ Calls POST /api/test/reset before acceptance project
frontend/tests/{rules,unit,integration,property}/_.spec.ts │ modify │ Task 11 │ Reset backend state in beforeEach where needed; update unlocked
│ │ │ synchronous clips.ts calls to async/await
docs/openapi.json │ create │ Task 12 │ Exported FastAPI OpenAPI spec (app.openapi()), sort_keys=True, indent=2
backend/tests/unit/test_openapi_contract.py │ create │ Task 12 │ E1–E8 documented, contract error statuses documented, binary request bodies, E8 string parameter, /api/test/reset absent under YAPPIFY_TEST_MODE=1
AGENTS.md, README.md, LEDGER.md │ modify (approval) │ Task 12 │ Update protected docs if approved; append ledger entry per task
──────
1.3 Data Shapes

Backend Pydantic & Internal Models (backend/app/schemas.py, backend/app/audio_validation.py)

    from datetime import datetime
    from fractions import Fraction
    from typing import Any, Literal
    from pydantic import BaseModel, ConfigDict, Field
    from pydantic.alias_generators import to_camel

    class CamelModel(BaseModel):
        model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")

    ErrorCode = Literal[
        "VALIDATION_ERROR",
        "OWNERSHIP_NOT_CONFIRMED",
        "UNSUPPORTED_FORMAT",
        "FILE_TOO_LARGE",
        "UPLOAD_FAILED",
        "INVALID_AUDIO",
        "DURATION_LIMIT",
        "CLIP_NOT_FOUND",
        "STORAGE_FAILED",
        "DECODER_UNAVAILABLE",
        "INTERNAL_ERROR",
    ]

    class ErrorBody(BaseModel):
        code: ErrorCode
        message: str = Field(min_length=1)
        details: dict[str, Any] | None = None

    class ErrorResponse(BaseModel):
        error: ErrorBody

    class HealthResponse(BaseModel):
        status: Literal["ok"]

    class CurrentUserResponse(CamelModel):
        id: str = Field(min_length=1)
        display_name: str = Field(min_length=1)

    class UploadQuery(CamelModel):
        file_name: str = Field(min_length=1, max_length=255)
        ownership_confirmed: bool

    class ClipBase(CamelModel):
        id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
        owner_id: str = Field(min_length=1)
        status: Literal["unpublished"]
        audio_url: str
        created_at: datetime

    class UploadClipResponse(ClipBase):
        source: Literal["upload"]
        mime_type: Literal["audio/mpeg", "audio/wav", "audio/mp4"]
        file_name: str = Field(min_length=1)
        duration_seconds: float = Field(gt=0, le=60, allow_inf_nan=False)
        byte_size: int = Field(gt=0, le=20_971_520)

    class RecordingClipResponse(ClipBase):
        source: Literal["recording"]
        mime_type: Literal["audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg"]
        duration_seconds: float = Field(ge=0, allow_inf_nan=False)
        byte_size: int = Field(gt=0, le=52_428_800)

Internal dataclasses (audio_validation.py):

• DeclaredFormat = Literal["mp3", "wav", "m4a"]
• ProbedAudio(container: str, audio_stream_count: int, sample_rate: int, container_duration: float | None) (frozen)
• ValidatedAudio(data: bytes, sha256: str, mime_type: str, duration: Fraction) (frozen)
• ApiError(code: ErrorCode, status: int, message: str, details: dict[str, Any] | None = None)

Frontend TypeScript Mirror (frontend/src/data/api.ts, frontend/src/data/clips.ts)

    export interface ApiErrorBody {
      error: {
        code:
          | "VALIDATION_ERROR"
          | "OWNERSHIP_NOT_CONFIRMED"
          | "UNSUPPORTED_FORMAT"
          | "FILE_TOO_LARGE"
          | "UPLOAD_FAILED"
          | "INVALID_AUDIO"
          | "DURATION_LIMIT"
          | "CLIP_NOT_FOUND"
          | "STORAGE_FAILED"
          | "DECODER_UNAVAILABLE"
          | "INTERNAL_ERROR";
        message: string;
        details: Record<string, unknown> | null;
      };
    }

    export interface CurrentUserResponse {
      id: string;
      displayName: string;
    }

    export interface UploadClipResponse {
      id: string;
      ownerId: string;
      status: "unpublished";
      source: "upload";
      mimeType: "audio/mpeg" | "audio/wav" | "audio/mp4";
      fileName: string;
      durationSeconds: number;
      byteSize: number;
      audioUrl: string;
      createdAt: string;
    }

    export interface RecordingClipResponse {
      id: string;
      ownerId: string;
      status: "unpublished";
      source: "recording";
      mimeType: "audio/webm" | "audio/ogg" | "audio/mp4" | "audio/wav" | "audio/mpeg";
      durationSeconds: number;
      byteSize: number;
      audioUrl: string;
      createdAt: string;
    }

clips.ts preserves CurrentUser, UnpublishedClip, getCurrentUser(): Promise<CurrentUser>, setUnpublishedClip(result, fileName, { ownershipConfirmed }): Promise<UnpublishedClip>, getUnpublishedClip(): Promise<UnpublishedClip | null>, removeUnpublishedClip(): Promise<void>, and adds saveRecordingClip(recorded: RecordedClip): Promise<PersistedRecording> and getCurrentRecordingClip(): Promise<PersistedRecording | null>.
──────
1.4 Database Schema (backend/app/db.py)

SQLite file at YAPPIFY_DB_PATH (default backend/data/yappify.db). Startup asserts sqlite3.sqlite_version_info >= (3, 37, 0). Every connection sets PRAGMA foreign_keys = ON; and PRAGMA journal_mode = WAL;.

    CREATE TABLE IF NOT EXISTS users (
      id           TEXT NOT NULL PRIMARY KEY CHECK (length(trim(id)) > 0),
      display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0)
    ) STRICT;

    INSERT OR IGNORE INTO users (id, display_name) VALUES ('user-1', 'Demo User');

    CREATE TABLE IF NOT EXISTS clips (
      id                INTEGER PRIMARY KEY AUTOINCREMENT,
      owner_id          TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      source            TEXT    NOT NULL CHECK (source IN ('recording', 'upload')),
      status            TEXT    NOT NULL DEFAULT 'unpublished' CHECK (status = 'unpublished'),
      mime_type         TEXT    NOT NULL CHECK (length(trim(mime_type)) > 0),
      original_filename TEXT        NULL,
      duration_seconds  REAL    NOT NULL CHECK (duration_seconds >= 0
                                            AND duration_seconds <= 1.7976931348623157e308),
      byte_size         INTEGER NOT NULL CHECK (byte_size > 0),
      sha256            TEXT    NOT NULL CHECK (length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
      audio             BLOB    NOT NULL CHECK (typeof(audio) = 'blob' AND length(audio) = byte_size),
      created_at        TEXT    NOT NULL,

      CHECK ((source = 'recording' AND original_filename IS NULL)
          OR (source = 'upload'    AND original_filename IS NOT NULL
                                   AND length(trim(original_filename)) > 0)),
      CHECK (source <> 'upload'    OR mime_type IN ('audio/mpeg', 'audio/wav', 'audio/mp4')),
      CHECK (source <> 'recording' OR mime_type IN ('audio/webm', 'audio/ogg', 'audio/mp4', 'audio/wav', 'audio/mpeg')),
      CHECK (source <> 'upload'    OR (duration_seconds > 0 AND duration_seconds <= 60)),
      CHECK (source <> 'upload'    OR byte_size <= 20971520),
      CHECK (source <> 'recording' OR byte_size <= 52428800),
      UNIQUE (owner_id, source)
    ) STRICT;

──────
1.5 How the Page Calls the API

1. Dev/Test Routing: frontend/vite.config.ts proxies /api/\* to the FastAPI backend (http://127.0.0.1:8000 by default). All frontend calls use relative /api/... paths so CORS is unnecessary in dev/test and builds stay origin-agnostic.
2. Mock Current User (E2): getCurrentUser() fetches GET /api/users/me instead of returning a hardcoded object.
3. Upload Flow (S-7 / E3, E4, E5, E8):
   • Initial Load: UploadClip.tsx calls getUnpublishedClip() on mount (GET /api/uploads/current -> 200 fetches GET {audioUrl} into a Blob and sets state; 404 CLIP_NOT_FOUND leaves state null).
   • File Selection: UploadClip.tsx runs uploadAudio(file, { ownershipConfirmed }) for instant browser pre-validation (ADR 0002), then calls setUnpublishedClip(result, file.name, { ownershipConfirmed }) which sends POST /api/uploads?fileName=<encoded>&ownershipConfirmed=true with raw File bytes and Content-Type: file.type || "application/octet-stream".
   • Success (201): Fetches GET {clip.audioUrl} into a Blob (AM-07), builds an UnpublishedClip using the server-measured durationSeconds (OQ-2) and id/ownerId/fileName, and updates state so UploadedClipView creates a blob: URL (preserving AC-1/AC-7 player behavior).
   • Error (400/413/415/422/500/503 or network error): Parses { error: { code, message } }, maps code to the matching UploadError subclass (UploadFailedError for UPLOAD_FAILED, VALIDATION_ERROR, STORAGE_FAILED, DECODER_UNAVAILABLE, INTERNAL_ERROR, or network errors per OQ-3), displays the message in <p role="alert">, and leaves any previous clip untouched (INV-10).
   • Remove: handleRemove awaits removeUnpublishedClip() (DELETE /api/uploads/current -> 204), then clears React state.
4. Recording Flow (S-1 / E6, E7, E8):
   • Initial Load: AudioRecorder.tsx calls GET /api/recordings/current on mount; if 200, fetches GET {audioUrl} into a Blob, creates a blob: URL, and sets status = "completed" with playable audio across page refreshes (INV-15).
   • Stop Recording: After stopRecording() produces the local RecordedClip (audio, durationSeconds, mimeType), AudioRecorder.tsx immediately creates and displays the local blob: URL so AC-1 remains responsive, and sends POST /api/recordings with raw recordedClip.audio bytes and Content-Type: recordedClip.mimeType.
   • Save Success (201): Updates stored duration from server response (OQ-2) and swaps to a Blob fetched from GET {audioUrl} (or keeps identical bytes as blob: URL).
   • Save Failure (OQ-11, AM-10): Keeps the local recording playback active and renders a separate non-blocking notice stating the recording could not be saved (status stays "completed" so AC-1 playback still works).

────── 2. Numbered Tasks (with AC & INV Mapping)

Each task corresponds to one atomic commit (Task F.N (AC-01, AC-07): ...) and one LEDGER.md entry.

1. Task 1 — Team Review, FINAL.md Rationale, and Committed Plan (AC-1, AC-7)
   • Files: docs/plans/backend-plan.md, FINAL.md, LEDGER.md.
   • Work: Apply team-review corrections to this plan, document at least one concrete plan change and why in FINAL.md (and ratify approved OQ/AM decisions if approved by team), and commit docs/plans/backend-plan.md before the first build commit.
   • Verifies: Planning gate complete; no code modified yet.
2. Task 2 — Backend Scaffolding, Dependencies, Ignore Rules, Config, Schemas & Error Envelope (AC-1, AC-7; INV-04, INV-05, INV-06, INV-09, INV-18)
   • Files: .gitignore (with approval), backend/requirements.txt (moved from root), backend/app/**init**.py, backend/app/config.py, backend/app/schemas.py, backend/app/errors.py, backend/app/main.py (skeleton with exception handlers & X-Test-Fault middleware).
   • Work: Recreate backend/.venv from backend/requirements.txt; implement CamelModel, ErrorResponse, UploadClipResponse, RecordingClipResponse, HealthResponse, CurrentUserResponse, and uniform { error: { code, message, details } } handlers (500 INTERNAL_ERROR, 500 STORAGE_FAILED, 422 VALIDATION_ERROR shape).
   • Makes pass: Error-shape contract across tests/api/test_ac01_ac07_errors.py::test_ac01_ac07_internal_error_500_every_endpoint (once routes exist) and Pydantic response constraints (INV-04, INV-05, INV-06, INV-09, INV-18).
3. Task 3 — SQLite Schema, Constraints, Seed & Atomic Repository (AC-1, AC-7; INV-01, INV-02, INV-03, INV-07, INV-08, INV-09, INV-10, INV-11, INV-13, INV-15, INV-16, INV-17, INV-18)
   • Files: backend/app/db.py, backend/tests/db/test_constraints.py.
   • Work: Implement SQLite 3.37+ startup check, WAL + foreign_keys=ON, users & clips STRICT DDL, idempotent 'user-1' seed, parse_clip_id, and BEGIN IMMEDIATE write transactions with pre-commit SHA-256 read-back verification (INV-08), plus YAPPIFY_TEST_MODE reset helper.
   • Makes pass: All backend/tests/db/test_constraints.py tests (INV-01, INV-02, INV-07, INV-09, INV-13, INV-16, INV-17, INV-18) and DB-level guarantees for INV-03, INV-08, INV-10, INV-11, INV-15.
4. Task 4 — Server-Side FFprobe/FFmpeg Audio Validation & Unit Tests (AC-1, AC-7; INV-04, INV-05, INV-14, INV-18, VR-01, VR-02)
   • Files: backend/app/audio_validation.py, backend/tests/unit/test_validators.py.
   • Work: Implement safe subprocess execution (shell=False, -nostdin -hide_banner -protocol_whitelist file), missing/non-executable binary detection (503 DECODER_UNAVAILABLE), ffprobe container/stream inspection (NO_AUDIO_STREAM, UNSUPPORTED_CONTAINER, CONTENT_FORMAT_MISMATCH), strict ffmpeg -xerror full decode to s16le + exact Fraction sample-count duration (UNDECODABLE, DECODE_TIMEOUT, INVALID_DURATION, DURATION_LIMIT), filename sanitization, and MIME normalization/derivation.
   • Makes pass: backend/tests/unit/test_validators.py and validation logic for INV-04, INV-05, INV-14, INV-18, VR-01, VR-02.
5. Task 5 — System Endpoints E1, E2 & Test Reset Route (AC-1, AC-7; INV-01, INV-16)
   • Files: backend/app/api/**init**.py, backend/app/api/system.py, backend/app/main.py.
   • Work: Implement E1 GET /api/health (DB connectivity + ffprobe/ffmpeg executable check -> 200/503/500), E2 GET /api/users/me (200 CurrentUserResponse from DB -> INV-01, INV-16), and test-only POST /api/test/reset (YAPPIFY_TEST_MODE=1, include_in_schema=False).
   • Makes pass: tests/api/test_ac01_ac07_basics.py::test_ac01_ac07_health_and_current_user (INV-01, INV-16) and E1/E2 paths of test_ac01_ac07_errors.py.
6. Task 6 — Upload Endpoints E3, E4, E5 (VR-01) & Property Tests (AC-7; INV-02, INV-04, INV-05, INV-06, INV-07, INV-09, INV-10, INV-11, INV-12, INV-13, VR-01)
   • Files: backend/app/api/uploads.py, backend/app/main.py, backend/tests/property/test_upload_properties.py.
   • Work: Implement E3 POST /api/uploads following VR-01 exact precedence (0 VALIDATION_ERROR, 1 OWNERSHIP_NOT_CONFIRMED, 2 UNSUPPORTED_FORMAT, 3 streaming FILE_TOO_LARGE at 20,971,520 B, 4 empty/disconnect UPLOAD_FAILED, 5 INVALID_AUDIO, 6 DURATION_LIMIT > 60 s unrounded, 7 atomic replace + Location: /api/uploads/current), E4 GET /api/uploads/current, and idempotent E5 DELETE /api/uploads/current (204).
   • Makes pass: All 39 tests in tests/api/test_ac07_uploads.py and backend/tests/property/test_upload_properties.py (AC-7, INV-02, INV-04, INV-05, INV-06, INV-07, INV-09, INV-10, INV-11, INV-12, INV-13, VR-01).
7. Task 7 — Recording Endpoints E6, E7 (VR-02) (AC-1; INV-03, INV-06, INV-07, INV-09, INV-13, INV-14, INV-18, VR-02)
   • Files: backend/app/api/recordings.py, backend/app/main.py.
   • Work: Implement E6 POST /api/recordings following VR-02 (1 DECLARED_TYPE_NOT_AUDIO 415, 2 streaming 52,428,800 B 413, 3 nonempty 400, 4 container map + strict decode 422, 5 declared vs derived MIME compatibility 422, 6 duration ≥ 0 with no 60 s cap, 7 atomic replace + Location: /api/recordings/current), and E7 GET /api/recordings/current.
   • Makes pass: All 19 tests in tests/api/test_ac01_recordings.py (AC-1, INV-03, INV-06, INV-13, INV-14, INV-18, VR-02).
8. Task 8 — Shared Audio Delivery E8, Coexistence, Persistence & Full API Suite Green (AC-1, AC-7; INV-03, INV-08, INV-15)
   • Files: backend/app/api/clips.py, backend/app/main.py.
   • Work: Implement E8 GET /api/clips/{clipId}/audio (parse_clip_id returning 404 CLIP_NOT_FOUND on any malformed/unknown ID, SHA-256 re-hash before serving returning 500 STORAGE_FAILED on mismatch, exact original bytes with Content-Type, Content-Length, Cache-Control: no-store, ignoring Range to always return 200).
   • Makes pass: All 9 tests in tests/api/test_ac01_ac07_audio.py, tests/api/test_ac01_ac07_coexistence.py, tests/api/test_ac01_ac07_persistence.py, and all 5 tests in tests/api/test_ac01_ac07_errors.py — 75/75 tests/api green (AC-1, AC-7, INV-03, INV-08, INV-15).
9. Task 9 — Characterization Tests & Verdict Parity (AC-1, AC-7; INV-04, INV-05, INV-10, INV-11)
   • Files: tests/characterization/clips.characterization.spec.ts, tests/characterization/test_upload_verdict_parity.py, frontend/playwright.config.ts (characterization project).
   • Work: Write and run characterization tests green against the current synchronous clips.ts before replacing it, and add server-vs-browser parity tests across shared fixtures.
   • Makes pass: tests/characterization/ baseline green (AC-7, INV-04, INV-05).
10. Task 10 — Frontend API Integration (AC-1, AC-7; INV-01, INV-02, INV-03, INV-08, INV-12, INV-15)
    • Files: frontend/src/data/api.ts, frontend/src/data/clips.ts, frontend/src/audio/upload.ts, frontend/src/components/UploadClip.tsx, frontend/src/components/AudioRecorder.tsx, frontend/vite.config.ts.
    • Work: Proxy /api in Vite; make clips.ts async over fetch('/api/...') + Blob fetch from E8; wire UploadClip.tsx and AudioRecorder.tsx to hydrate on mount and persist on stop/upload/remove (preserving local playback on recording save failure per OQ-11).
    • Makes pass: End-to-end persistence across refreshes for AC-1 and AC-7 (INV-01, INV-02, INV-03, INV-08, INV-12, INV-15).
11. Task 11 — Playwright Serial Isolation, Test Reset & Unlocked Test Updates (AC-1, AC-7; INV-02, INV-03, INV-10, INV-15)
    • Files: frontend/playwright.config.ts, frontend/tests/e2e-setup/reset.setup.ts, unlocked specs in frontend/tests/{rules,unit,integration,property}/\*.spec.ts.
    • Work: Configure fullyParallel: false, workers: 1, second webServer (uvicorn with temp YAPPIFY_DB_PATH & YAPPIFY_TEST_MODE=1), reset setup project for acceptance, and beforeEach reset + async clips.ts updates in unlocked tests; add E2E reload persistence check in unlocked tests (TW-012).
    • Makes pass: Full cd frontend && npm test green with live FastAPI + SQLite backend (AC-1, AC-7, INV-15).
12. Task 12 — OpenAPI Export, Protected Docs (if approved), FINAL.md Invariant Table & Final Gate (AC-1, AC-7; INV-01–INV-18, VR-01, VR-02)
    • Files: docs/openapi.json, FINAL.md, LEDGER.md, (and AGENTS.md / README.md only with explicit approval).
    • Work: Export docs/openapi.json, update FINAL.md §4 from "Planned" to verified enforcement locations and test results, verify all fresh-clone commands (backend/, frontend/, tests/api/, tests/characterization/).
    • API docs verification (team review, 2026-12-06): `GET /docs` (Swagger UI) and `GET /openapi.json` answer 200 from a running app; `backend/tests/unit/test_openapi_contract.py` asserts E1–E8 are documented, every contract error status is documented, E3/E6 request bodies are `format: binary`, E8's parameter is documented as a string, and `/api/test/reset` is absent with `YAPPIFY_TEST_MODE=1`; `docs/openapi.json` is exported with `sort_keys=True, indent=2`; evidence goes to `evidence/final/`.
    • Makes pass: Full completion gate (AC-1, AC-7, INV-01–INV-18, VR-01, VR-02).

──────
Verification Plan

Automated Tests (run after implementation, before final completion claim)

• Backend unit, DB constraint, and property tests:
• cd backend && .venv/bin/python -m pytest (with coverage: .venv/bin/python -m pytest --cov=app --cov-report=term-missing)
• Root API acceptance tests (75 tests):
• backend/.venv/bin/python -m pytest tests/api
• Characterization & parity tests:
• backend/.venv/bin/python -m pytest tests/characterization/test_upload_verdict_parity.py
• cd frontend && npm test (runs Playwright reset, acceptance, rules, unit, integration, property, and characterization projects against live Vite + uvicorn)
• Build & coverage checks:
• cd frontend && npm run build
• cd frontend && npm run test:coverage
• Locked test immutability check:
• git diff m2-tests-locked -- frontend/tests/acceptance (must be empty)

Manual Verification

1. Start backend (cd backend && .venv/bin/uvicorn app.main:app --reload) and frontend (cd frontend && npm run dev).
2. Record an audio clip (Record -> Stop -> Play), refresh the browser, and verify the recording remains playable (AC-1, INV-15).
3. Confirm ownership checkbox, upload .wav, .mp3, and .m4a clips (≤ 60 s, ≤ 20 MB), verify playback and "Unpublished" status survive browser refresh and backend restart, and verify Remove clears the upload (AC-7, INV-15) without disturbing the recording (INV-03).
