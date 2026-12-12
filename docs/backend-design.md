# Yappify Backend Design — S-1 (AC-1) and S-7 (AC-7)

> **Status: planned design — not implemented, not verified.**
> No backend code, database, table, constraint, model, test, or fixture described here exists yet. Every enforcement location and test name below is a plan. Real enforcement locations and test results will be added only after test-first implementation. The resolutions in §1 and amendments in §2 were **approved by the team on 2026-12-06** and are ratified in `docs/design/S-1.md` §5/§8 and `docs/design/S-7.md` §8; the design itself remains unimplemented and unverified.

Final Milestone, Deliverable 2 (2a data model, 2b API contract, 2c typed models and invariant traceability). Stack: Python, FastAPI, Pydantic v2, SQLite (stdlib `sqlite3`, no ORM), audio stored as BLOBs, FFmpeg/FFprobe for server-side audio verification. The mock current user remains (no authentication).

Sources: `docs/design/S-1.md`, `docs/design/S-7.md` (§5 Data, §6 Rules, §8 Decisions), `frontend/src/audio/{recorder,upload,constants}.ts`, `frontend/src/data/clips.ts`, `frontend/src/components/{AudioRecorder,UploadClip,UploadedClipView}.tsx`, the locked acceptance tests `frontend/tests/acceptance/ac-01-record.spec.ts` and `ac-07-upload.spec.ts`, `FINAL.md`, `MILESTONE2.md`.

---

## 1. Resolutions of open questions (team-approved 2026-12-06)

| OQ | Question | Proposed resolution |
|---|---|---|
| OQ-1 | Maximum recording duration (S-1 open question 1) | No maximum recording duration for this milestone. |
| OQ-2 | Authoritative duration | The server-measured duration (from decoded samples, §6) is stored and displayed. |
| OQ-3 | Errors for network/server failures | Network, server, decoder-availability, and storage failures map to `UploadFailedError` on the frontend. |
| OQ-4 | Ownership-confirmation record | Enforced on every upload request; never stored permanently. |
| OQ-5 | Recording cardinality | One current recording and one current upload per user; both may coexist; both remain `unpublished`; recording deletion is out of scope. |
| OQ-6 | Recording validation | The server independently validates recorded audio content and duration, including browser-generated WebM. S-7 format restrictions and the 60 s limit do not apply to S-1. |
| OQ-7 | Recording size | Technical safeguard of 52,428,800 bytes (50 MiB) per recording request, approved 2026-12-06. The S-7 limit stays 20,971,520 bytes. |
| OQ-8 | Interrupted recordings (S-1 open question 2) | Only completed recordings are submitted. Recovery is out of scope. |
| OQ-9 | Upload transport | Raw binary request bodies (no multipart). |
| OQ-10 | HTTP Range | Deferred; playback uses Blob URLs built from the complete response. |
| OQ-11 | Recording save failure | Local recording playback is preserved; a separate message states the recording was not saved. |
| OQ-12 | Mock current user | The backend owns the mock current user (`GET /api/users/me`). |

## 2. Amendments to earlier design decisions (team-approved 2026-12-06)

These supersede the listed decisions from 2026-12-06 and are ratified in `docs/design/S-1.md` §5/§8 and `docs/design/S-7.md` §8, where each amended decision carries an amendment line citing its AM ID and the approval date.

| ID | Amends | Proposed superseding decision |
|---|---|---|
| AM-01 | S-7 decision 7 (browser memory) | Accepted uploads are persisted in the backend SQLite database and survive page refreshes and backend restarts. |
| AM-02 | S-7 decision 8 (no backend) | Uploads are sent to the backend as raw binary over HTTP. The backend owns the mock current user. Authentication remains out of scope. |
| AM-03 | S-7 decision 9 (browser format validation) | Browser checks remain as fast pre-checks; the server is authoritative. It re-checks extension and declared MIME, then the actual content with FFprobe/FFmpeg. Declared-format failures → `UnsupportedFormatError`; content contradicting the declared format → `InvalidAudioError`. |
| AM-04 | S-7 decision 10 (HTML metadata duration) | Duration is measured on the server from decoded audio samples, not from HTML or container metadata, and is never rounded before validation. |
| AM-05 | S-7 decision 12 (validation order; UploadFailedError scope) | The validation order is VR-01 (§4), formalizing the approved ownership-first deviation. The sentence "UploadFailedError refers to local file loading rather than a backend upload request" is replaced: `UploadFailedError` also covers network, server, decoder-availability, and storage failures. |
| AM-06 | S-7 decision 13 (confirmation) | Clarification: confirmation is enforced in the frontend and on every backend upload request, and is still not stored. |
| AM-07 | S-7 decision 14 (UploadResult.audio is the original File) | The playback Blob contains the original bytes as stored by the server, byte-identical to the selected file, rather than the `File` object itself. |
| AM-08 | S-7 decision 16 (testing) | Testing adds root-level API acceptance tests (`tests/api/`) and characterization tests (`tests/characterization/`). |
| AM-09 | S-1 §8 open questions 1 and 2 | Q1: no maximum duration this milestone (OQ-1). Q2: only completed recordings are submitted; recovery out of scope (OQ-8). |
| AM-10 | S-1 (new decisions) | Completed recordings persist, one current recording per user (OQ-5). The server validates content and duration (OQ-6). 50 MiB request cap (OQ-7). The stored MIME type is derived from the actual content (VR-02). Containers other than WebM, Ogg, MP4, WAV, and MP3 are rejected (`UNSUPPORTED_CONTAINER`) — a new S-1 rule. Local playback is preserved if saving fails (OQ-11). Microphone permission and the active recording state remain browser-side. |
| AM-11 | S-1 §5 (`durationSeconds` nonnegative) | Stored duration stays finite and ≥ 0; additionally, a recording that yields no decodable samples is rejected (new rule following from OQ-6). |

### Protected files requiring separate authorization (not changed by this design)

- `AGENTS.md`: extend acceptance-test immutability to `tests/api/` and `tests/characterization/` once locked; correct the path `frontend/tests/ac-*.spec.ts` to `frontend/tests/acceptance/ac-*.spec.ts`; add root `python -m pytest tests/api` and the characterization run to the completion gate; update the stale "no coverage script" note (`frontend/package.json` has `test:coverage`); add FFmpeg/FFprobe as a prerequisite.
- `README.md`: FFmpeg/FFprobe prerequisite, backend run and test instructions.
- `.gitignore` (currently untracked): must ignore `backend/data/`, `*.db`, `.venv/`, `__pycache__/` before any database file exists.
- Any future Python requirements lockfile.

---

## 3. Data model (Deliverable 2a)

One SQLite file at `backend/data/yappify.db`, overridable with the `YAPPIFY_DB_PATH` environment variable (tests use temporary paths). Every connection executes `PRAGMA foreign_keys = ON;` (SQLite leaves foreign keys off by default) and `PRAGMA journal_mode = WAL;`. Startup refuses to run if `sqlite3.sqlite_version` is below 3.37 (required for `STRICT` tables).

```sql
CREATE TABLE users (
  id           TEXT NOT NULL PRIMARY KEY CHECK (length(trim(id)) > 0),
  display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0)
) STRICT;

-- Idempotent seed at startup; same values as MOCK_CURRENT_USER in frontend/src/data/clips.ts
INSERT OR IGNORE INTO users (id, display_name) VALUES ('user-1', 'Demo User');

CREATE TABLE clips (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,      -- never reused; exposed as "clip-<id>"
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
  created_at        TEXT    NOT NULL,                       -- ISO-8601 UTC, set by the server

  CHECK ((source = 'recording' AND original_filename IS NULL)
      OR (source = 'upload'    AND original_filename IS NOT NULL
                               AND length(trim(original_filename)) > 0)),
  CHECK (source <> 'upload'    OR mime_type IN ('audio/mpeg', 'audio/wav', 'audio/mp4')),
  CHECK (source <> 'recording' OR mime_type IN ('audio/webm', 'audio/ogg', 'audio/mp4', 'audio/wav', 'audio/mpeg')),
  CHECK (source <> 'upload'    OR (duration_seconds > 0 AND duration_seconds <= 60)),
  CHECK (source <> 'upload'    OR byte_size <= 20971520),
  CHECK (source <> 'recording' OR byte_size <= 52428800),   -- pending OQ-7 approval
  UNIQUE (owner_id, source)
) STRICT;
```

### Field summary

| Table.field | Type | Required | Unique / FK | Notes |
|---|---|---|---|---|
| `users.id` | TEXT | NOT NULL | PRIMARY KEY | `'user-1'` seed |
| `users.display_name` | TEXT | NOT NULL | — | non-blank |
| `clips.id` | INTEGER | NOT NULL (PK) | PRIMARY KEY AUTOINCREMENT | strictly increasing, never reused |
| `clips.owner_id` | TEXT | NOT NULL | FK → `users.id` ON DELETE CASCADE | always the server-side mock user |
| `clips.source` | TEXT | NOT NULL | part of UNIQUE(owner_id, source) | `'recording'` or `'upload'` only |
| `clips.status` | TEXT | NOT NULL | — | `'unpublished'` only |
| `clips.mime_type` | TEXT | NOT NULL | — | uploads: normalized S-7 MIME; recordings: derived from content |
| `clips.original_filename` | TEXT | uploads: NOT NULL and non-blank; recordings: must be NULL | — | path components stripped |
| `clips.duration_seconds` | REAL | NOT NULL | — | server-measured from decoded samples, unrounded |
| `clips.byte_size` | INTEGER | NOT NULL | — | equals `length(audio)` |
| `clips.sha256` | TEXT | NOT NULL | — | lowercase hex digest of `audio` |
| `clips.audio` | BLOB | NOT NULL | — | original bytes as received |
| `clips.created_at` | TEXT | NOT NULL | — | ISO-8601 UTC |

Type and value safety: `STRICT` rejects values of the wrong storage class in every column (for example TEXT or INTEGER in `audio`); `typeof(audio) = 'blob'` makes this explicit. Any `source` outside `'recording'`/`'upload'` fails its CHECK. SQLite stores NaN as NULL, which `NOT NULL` rejects; ±Infinity fails the range CHECK.

Deliberately **not** stored: ownership confirmation (S-7 decision 13, OQ-4); browser recording state (`idle`/`recording`/`error`); client-reported durations or MIME types; any transcoded audio.

---

## 4. Validation order and error precedence

The first failing step determines the response. No step writes to the database before step 7.

### VR-01 — upload (`POST /api/uploads`)

| Step | Check | Failure: HTTP, `code` | Frontend error |
|---|---|---|---|
| 0 | Request shape: `ownershipConfirmed` present and a boolean; `fileName` present, 1–255 characters. The body is not read. | 422 `VALIDATION_ERROR` | `UploadFailedError` |
| 1 | Ownership: `ownershipConfirmed` is `true` | 422 `OWNERSHIP_NOT_CONFIRMED` | `OwnershipNotConfirmedError` |
| 2 | **Declared format:** extension ∈ {`.mp3`, `.wav`, `.m4a`} (case-insensitive); a present `Content-Type` other than `application/octet-stream` must be one of that extension's variants (MP3: `audio/mpeg`, `audio/mp3`; WAV: `audio/wav`, `audio/x-wav`, `audio/wave`; M4A: `audio/mp4`, `audio/x-m4a`, `audio/m4a`). Absent or `application/octet-stream` = missing MIME, permitted by S-7 decision 9. Audio-only `.mp4` is rejected. | 415 `UNSUPPORTED_FORMAT` | `UnsupportedFormatError` |
| 3 | Size: `Content-Length` > 20,971,520, or streamed byte count exceeds it (reading stops) | 413 `FILE_TOO_LARGE` | `FileSizeLimitError` |
| 4 | Readable and nonempty: body fully received (no client disconnect), length > 0 | 400 `UPLOAD_FAILED` | `UploadFailedError` |
| 5 | **Actual format and decodability** (§6): detected container family matches the declared extension; ≥ 1 audio stream; strict full decode succeeds; > 0 samples | 422 `INVALID_AUDIO`, `details.reason` ∈ {`CONTENT_FORMAT_MISMATCH`, `NO_AUDIO_STREAM`, `UNDECODABLE`, `DECODE_TIMEOUT`} | `InvalidAudioError` |
| 6 | Duration from decoded samples: finite and > 0, else 422 `INVALID_AUDIO` (`INVALID_DURATION`); ≤ 60 compared exactly, else 422 `DURATION_LIMIT` | 422 | `InvalidAudioError` / `DurationLimitError` |
| 7 | Persistence: one `BEGIN IMMEDIATE` transaction — delete the previous upload row, insert the new row, read it back, verify SHA-256, commit | 500 `STORAGE_FAILED` (rolled back; previous upload untouched) | `UploadFailedError` |
| any | FFmpeg/FFprobe missing, not executable, or older than 9.1 at request time (§11, "FFmpeg toolchain floor"); a missing or old toolchain refuses startup instead | 503 `DECODER_UNAVAILABLE` | `UploadFailedError` |
| any | Unexpected exception | 500 `INTERNAL_ERROR` | `UploadFailedError` |

Step 0 validates only request syntax and never reads the file, so ownership remains the first rule applied to an upload. Step 2 examines only client claims (declared-format errors, 415); step 5 examines only the actual bytes (content errors, 422).

### VR-02 — recording (`POST /api/recordings`)

S-7's format list, extension rules, and 60-second limit **do not apply**.

| Step | Check | Failure |
|---|---|---|
| 1 | Declared MIME syntax: a present `Content-Type` must parse as `audio/<subtype>[;params]` or be `application/octet-stream` (syntax only, not a format list) | 415 `UNSUPPORTED_FORMAT` (`DECLARED_TYPE_NOT_AUDIO`) |
| 2 | Size ≤ 52,428,800 bytes (pending OQ-7) | 413 `FILE_TOO_LARGE` |
| 3 | Readable and nonempty | 400 `UPLOAD_FAILED` |
| 4 | Actual container and decodability (§6). Detected container maps to a playable audio MIME: `matroska,webm` → `audio/webm`; `ogg` → `audio/ogg`; `mov,mp4,m4a,3gp,3g2,mj2` → `audio/mp4`; `wav` → `audio/wav`; `mp3` → `audio/mpeg`. ≥ 1 audio stream; strict decode succeeds; > 0 samples. | 422 `INVALID_AUDIO` (`UNSUPPORTED_CONTAINER`, `NO_AUDIO_STREAM`, `UNDECODABLE`, `DECODE_TIMEOUT`) |
| 5 | Declared/actual compatibility: if the declared essence is `audio/*`, after alias normalization (`audio/x-wav`, `audio/wave` → `audio/wav`; `audio/mp3` → `audio/mpeg`; `audio/x-m4a`, `audio/m4a` → `audio/mp4`) and ignoring parameters such as `codecs=opus`, it must equal the derived MIME | 422 `INVALID_AUDIO` (`CONTENT_FORMAT_MISMATCH`) |
| 6 | Duration from decoded samples: finite and ≥ 0; no upper limit | 422 `INVALID_AUDIO` (`INVALID_DURATION`) |
| 7 | Persistence (as VR-01 step 7). The stored `mime_type` is **always the derived MIME**, never the request header. | 500 `STORAGE_FAILED` |
| any | Decoder unavailable / unexpected exception | 503 `DECODER_UNAVAILABLE` / 500 `INTERNAL_ERROR` |

The container map covers what `MediaRecorder` produces in Chromium, Firefox, and Safari (WebM, Ogg, MP4), plus WAV and MP3, so every stored MIME type is browser-playable.

---

## 5. API contract (Deliverable 2b)

Base path `/api`. JSON bodies use camelCase. The Vite dev server will proxy `/api` to the backend (later implementation task).

### Error response shape (every error, every endpoint)

```json
{ "error": { "code": "DURATION_LIMIT", "message": "Audio clips must be 60 seconds or shorter.", "details": null } }
```

Custom handlers convert `HTTPException`, `RequestValidationError`, and unhandled exceptions to this shape. `message` reuses the exact user-facing string of the corresponding frontend error class; codes with no frontend counterpart use `UploadFailedError`'s message.

| `code` | HTTP | `details` | Frontend mapping |
|---|---|---|---|
| `VALIDATION_ERROR` | 422 | `{ "fields": [...] }` | `UploadFailedError` |
| `OWNERSHIP_NOT_CONFIRMED` | 422 | null | `OwnershipNotConfirmedError` |
| `UNSUPPORTED_FORMAT` | 415 | `{ "reason"?: "DECLARED_TYPE_NOT_AUDIO" }` | `UnsupportedFormatError` |
| `FILE_TOO_LARGE` | 413 | `{ "limitBytes": n }` | `FileSizeLimitError` |
| `UPLOAD_FAILED` | 400 | null | `UploadFailedError` |
| `INVALID_AUDIO` | 422 | `{ "reason": "CONTENT_FORMAT_MISMATCH" \| "NO_AUDIO_STREAM" \| "UNDECODABLE" \| "DECODE_TIMEOUT" \| "UNSUPPORTED_CONTAINER" \| "INVALID_DURATION" }` | `InvalidAudioError` |
| `DURATION_LIMIT` | 422 | null | `DurationLimitError` |
| `CLIP_NOT_FOUND` | 404 | null | — |
| `STORAGE_FAILED` | 500 | null | `UploadFailedError` |
| `DECODER_UNAVAILABLE` | 503 | null | `UploadFailedError` |
| `INTERNAL_ERROR` | 500 | null | `UploadFailedError` |

### Endpoints

| # | Method and path | Request | Success | Errors (precedence order) | AC |
|---|---|---|---|---|---|
| E1 | `GET /api/health` | — | 200 `HealthResponse` (checks database connection and FFprobe on PATH) | 503 `DECODER_UNAVAILABLE`; 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-1, AC-7 |
| E2 | `GET /api/users/me` | — | 200 `CurrentUserResponse` | 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-1, AC-7 |
| E3 | `POST /api/uploads?fileName=<string>&ownershipConfirmed=<boolean>` | Raw binary body; optional `Content-Type` (declared MIME or `application/octet-stream`) | **201** `UploadClipResponse`; `Location: /api/uploads/current` | VR-01: 422 `VALIDATION_ERROR` → 422 `OWNERSHIP_NOT_CONFIRMED` → 415 `UNSUPPORTED_FORMAT` → 413 `FILE_TOO_LARGE` → 400 `UPLOAD_FAILED` → 422 `INVALID_AUDIO` → 422 `DURATION_LIMIT` → 500 `STORAGE_FAILED`; any point: 503 `DECODER_UNAVAILABLE`, 500 `INTERNAL_ERROR` | AC-7 |
| E4 | `GET /api/uploads/current` | — | 200 `UploadClipResponse` | 404 `CLIP_NOT_FOUND` (no current upload); 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-7 |
| E5 | `DELETE /api/uploads/current` | — | **204**, empty body, whether or not a current upload exists (idempotent, preserving `removeUnpublishedClip`) | 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-7 |
| E6 | `POST /api/recordings` | Raw binary body; optional `Content-Type` (MediaRecorder MIME) | **201** `RecordingClipResponse`; `Location: /api/recordings/current` | VR-02: 415 `UNSUPPORTED_FORMAT` → 413 `FILE_TOO_LARGE` → 400 `UPLOAD_FAILED` → 422 `INVALID_AUDIO` → 500 `STORAGE_FAILED`; any point: 503 `DECODER_UNAVAILABLE`, 500 `INTERNAL_ERROR` | AC-1 |
| E7 | `GET /api/recordings/current` | — | 200 `RecordingClipResponse` | 404 `CLIP_NOT_FOUND`; 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-1 |
| E8 | `GET /api/clips/{clipId}/audio` | Path `clipId` (string) | **200**, complete original bytes; `Content-Type` = stored `mime_type`; `Content-Length` = `byte_size`; `Cache-Control: no-store`. No Range, 206, or 416. | 404 `CLIP_NOT_FOUND` (malformed, unknown, or not owned by the current user); 500 `STORAGE_FAILED` (including SHA-256 mismatch on read); 500 `INTERNAL_ERROR` | AC-1, AC-7 |

No endpoint publishes a clip, changes its status, or deletes a recording.

**E8 `clipId` consistency.** The path parameter is declared as a plain `str` with no FastAPI/Pydantic `pattern`, so automatic validation cannot produce 422. The handler (`parse_clip_id`) accepts only `^clip-[1-9][0-9]{0,18}$` whose numeric part fits a signed 64-bit integer; anything else (`abc`, `clip-0`, `clip-01`, `123`, overflow) returns 404 `CLIP_NOT_FOUND`, identical to an unknown or non-owned id. OpenAPI documents the parameter as `{"type": "string"}` with a description of the format and 404 behavior, and lists 404 but not 422 for E8.

### OpenAPI representation (to be exported as `docs/openapi.json` after implementation)

- **Typed query parameters (E3):** declared with `Query(...)` so the schema shows `fileName: string (minLength 1, maxLength 255)` and `ownershipConfirmed: boolean`, both required. They are resolved inside the handler's ordered checks so that framework validation never reorders VR-01.
- **Raw binary requests (E3, E6):** read with `request.stream()` and documented via `openapi_extra={"requestBody": {"required": true, "content": {...: {"schema": {"type": "string", "format": "binary"}}}}}`, with content types `audio/mpeg`, `audio/wav`, `audio/mp4`, `application/octet-stream` for E3 and `audio/*`, `application/octet-stream` for E6.
- **JSON responses:** `response_model=` for every 2xx JSON body.
- **Binary response (E8):** returned with `Response(content=..., media_type=...)` and documented as `content: {"audio/*": {"schema": {"type": "string", "format": "binary"}}}`.
- **Errors:** every status above listed in `responses={status: {"model": ErrorResponse, "description": ...}}`.
- **Test-only route:** `POST /api/test/reset` (§9) exists only when `YAPPIFY_TEST_MODE=1` and is excluded from the published schema (`include_in_schema=False`).
- **Served documentation (team review, 2026-12-06):** `GET /docs` (Swagger UI) and `GET /openapi.json` must answer 200 from a running app, the reset route must not appear in either, and the committed `docs/openapi.json` is exported deterministically (`sort_keys=True`, `indent=2`) so review diffs stay readable. Swagger UI loads its assets from a CDN, so `/openapi.json` is the offline proof.

---

## 6. Server-side audio verification

Client-supplied extension, MIME type, and duration are treated as claims only.

- **Original bytes unchanged.** The received bytes are held in memory exactly as received. FFprobe/FFmpeg read a temporary copy (`NamedTemporaryFile`, deleted in `finally`); a seekable file is needed because M4A often places `moov` at the end. No FFmpeg output is ever written to storage.
- **Process safety.** Arguments are passed as a list with `shell=False`, plus `-nostdin -hide_banner -protocol_whitelist file` (prevents following external references). Timed-out processes are killed. A toolchain missing at request time → 503 `DECODER_UNAVAILABLE`; missing at boot → the application refuses to start (§11).
- **Probe** (timeout 10 s, matching the frontend `METADATA_TIMEOUT_MS`): `ffprobe -v error -show_format -show_streams -of json <tmp>` yields container family (`format_name`), audio streams, and the first audio stream's sample rate. Attached-picture (cover art) and data streams are ignored. There is no codec allow-list and no hand-written magic-byte check, so valid MP3s with ID3 tags, non-PCM WAVs, or ALAC M4As are not rejected. Upload container families: `.wav` ↔ `wav`; `.mp3` ↔ `mp3`; `.m4a` ↔ `mov,mp4,m4a,3gp,3g2,mj2`.
- **Strict decode, which is also the duration measurement** (timeout 30 s for uploads; 120 s for recordings, approved 2026-12-06, because OQ-1 sets no duration cap):

  ```
  ffmpeg -v error -xerror -nostdin -hide_banner -protocol_whitelist file \
         -i <tmp> -map 0:a:0 -vn -sn -dn -ac 1 -ar <probed_rate> -f s16le pipe:1
  ```

  Output is streamed and its bytes counted, never stored. **Rejected as `UNDECODABLE`** if the exit code is nonzero (`-xerror` stops on the first decoding error), any error-level line appears on stderr, or zero samples are produced. FFmpeg's default error detection is kept; stricter flags such as `-err_detect crccheck` are not added because they would reject files browsers play normally.
- **Duration** = `Fraction(decoded_bytes // 2, probed_rate)` (mono signed 16-bit, 2 bytes per sample) — exact, unrounded, measured from the actual audio. The `> 0` and `≤ 60` checks compare this `Fraction`; the stored REAL is its float value.
- **Misleading container metadata.** Header or container durations are never used for validation. A WAV header claiming 5 s over 90 s of data, an MP3 Xing header claiming 30 s over 70 s of frames, and WebM without any duration are all measured from samples. The probed container duration is logged next to the decoded duration, with a warning when they differ by more than 1 s; this does not affect the result. Gapless MP3 trimming follows the LAME/iTunes tags as FFmpeg applies them; only the first audio stream is measured.
- **Ordering.** The full file is decoded before the duration check, so a long file corrupted near its end yields `INVALID_AUDIO`, not `DURATION_LIMIT` (VR-01 order).

### Dependencies requiring approval (none installed)

| Dependency | Purpose | Notes |
|---|---|---|
| `fastapi`, `pydantic` v2, `uvicorn` | Approved stack | Pinned in `backend/requirements.txt` |
| `pytest`, `pytest-cov`, `httpx` | Tests, coverage, `TestClient` | Development requirements |
| `hypothesis` | Property-based tests | Development requirement |
| FFmpeg and FFprobe system binaries, **9.1 or newer** (required) | Real decode and sample-based duration for MP3, M4A, WAV, WebM, Ogg. 8.0.x decodes a valid WebM/Opus correctly but logs `Error parsing Opus packet header.` on stderr, which the rejection rule above turns into a failure — every browser recording is rejected there (§11, "FFmpeg toolchain floor"). | Not pip-installable; required on every teammate machine and any CI; enforced at startup and listed in README/AGENTS.md prerequisites |

Not needed: `python-multipart` (raw bodies, OQ-9). Not recommended: PyAV (heavy bundled build), mutagen (GPL, header parsing only, no real decode).

---

## 7. Typed models (Deliverable 2c) — planned `backend/app/schemas.py`

```python
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")

ErrorCode = Literal["VALIDATION_ERROR", "OWNERSHIP_NOT_CONFIRMED", "UNSUPPORTED_FORMAT",
                    "FILE_TOO_LARGE", "UPLOAD_FAILED", "INVALID_AUDIO", "DURATION_LIMIT",
                    "CLIP_NOT_FOUND", "STORAGE_FAILED", "DECODER_UNAVAILABLE", "INTERNAL_ERROR"]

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
```

The `ClipBase.id` pattern applies to **responses** only; the E8 path parameter is a plain `str` checked by `parse_clip_id(raw: str) -> int | None` (§5).

Planned internal types (`backend/app/audio_validation.py`): `DeclaredFormat = Literal["mp3", "wav", "m4a"]`; frozen dataclass `ProbedAudio(container: str, audio_stream_count: int, sample_rate: int, container_duration: float | None)`; frozen dataclass `ValidatedAudio(data: bytes, sha256: str, mime_type: str, duration: Fraction)`; exception `ApiError(code: ErrorCode, status: int, message: str, details: dict | None)`.

Planned TypeScript mirror (later task, `frontend/src/data/api.ts`): `ApiErrorBody`, `UploadClipResponse`, `RecordingClipResponse`, `CurrentUserResponse`. `frontend/src/data/clips.ts` keeps its exported names (`getCurrentUser`, `setUnpublishedClip`, `getUnpublishedClip`, `removeUnpublishedClip`, `CurrentUser`, `UnpublishedClip`); they become asynchronous and fetch audio bytes into a `Blob`, so playback still uses `blob:` URLs (the locked AC-1 test asserts `src` matches `/^blob:/`).

---

## 8. Invariants and planned traceability — **planned, not implemented, not verified**

Tests verify invariants; runtime backend logic and database constraints enforce them.

**INV-08 enforcement and the stored SHA-256.** Runtime enforcement: (1) the service stores the exact `bytes` object received; no code path writes FFmpeg output; (2) the SHA-256 of the received bytes is computed first; inside the write transaction the inserted BLOB is read back and its digest must match before `COMMIT`, otherwise rollback and 500 `STORAGE_FAILED`; (3) E8 re-hashes the BLOB before serving it and returns 500 `STORAGE_FAILED` instead of corrupted audio on mismatch. Storing the digest is justified because byte-for-byte comparison in tests only shows correct behavior during that test run; the stored 64-character digest lets the running backend detect corrupted writes or reads after any restart. Tests still compare downloaded bytes directly against fixture bytes and do not trust the stored digest.

| ID | Invariant (stored data) | Source | Planned enforcement (runtime) | Planned verifying test |
|---|---|---|---|---|
| INV-01 | Every clip has exactly one existing owner; the owner never comes from the request | S-7 d8; `clips.ts` `ownerId` | FK + `foreign_keys=ON` in `db.connect()`; service uses the server-side mock user | `backend/tests/db/test_constraints.py::test_inv01_fk_enforced`; `tests/api/test_ac01_ac07_basics.py::test_ac01_ac07_health_and_current_user` |
| INV-02 | At most one current upload per user | S-7 d11 | `UNIQUE(owner_id, source)` + replace transaction | `backend/tests/db/test_constraints.py::test_inv02_unique_upload_slot` |
| INV-03 | At most one current recording per user; it coexists with the upload | OQ-5 | Same UNIQUE constraint | `tests/api/test_ac01_recordings.py::test_ac01_new_recording_replaces_previous`; `tests/api/test_ac01_ac07_coexistence.py::test_ac01_ac07_recording_and_upload_coexist` |
| INV-04 | Uploads are MP3, WAV, or M4A with normalized MIME, and content matches the declared format | S-7 d4, d9, §6 | VR-01 steps 2 and 5; DB CHECK; `Literal` | `tests/api/test_ac07_uploads.py::test_ac07_accepts_mp3_wav_m4a_normalized_mime`, `::test_ac07_unsupported_declared_format_415`, `::test_ac07_invalid_audio_422_reasons` |
| INV-05 | Upload duration is finite, 0 < d ≤ 60, measured from decoded samples, unrounded | S-7 d5, d10, §6 | VR-01 step 6; DB CHECK; Pydantic field constraints | `tests/api/test_ac07_uploads.py::test_ac07_duration_limit_422_boundaries`, `::test_ac07_misleading_header_duration_uses_decoded_audio` |
| INV-06 | Uploads ≤ 20,971,520 bytes; recordings ≤ 52,428,800 bytes (pending) | S-7 d11; OQ-7 | Streaming byte limit; DB CHECK | `tests/api/test_ac07_uploads.py::test_ac07_file_too_large_413`, `::test_ac07_exact_size_limit_accepted`; `tests/api/test_ac01_recordings.py::test_ac01_recording_too_large_413` |
| INV-07 | Audio is a nonempty BLOB and `byte_size = length(audio)` | S-1 §6; S-7 d12 | VR step "readable and nonempty"; `STRICT`; CHECK | `backend/tests/db/test_constraints.py::test_inv07_blob_type_and_size` |
| INV-08 | Stored and served bytes are identical to received bytes | S-7 d14 | SHA-256 verified on read-back before commit and before serving (above) | `tests/api/test_ac01_ac07_audio.py::test_ac01_ac07_audio_bytes_roundtrip_identical`, `::test_ac01_ac07_stored_hash_mismatch_returns_500` |
| INV-09 | Every clip is `unpublished` | S-7 d1, d14; S-1 d3 | CHECK; `Literal`; no status-changing endpoint | `backend/tests/db/test_constraints.py::test_inv09_status_check` |
| INV-10 | A rejected upload leaves the current upload unchanged (row, id, bytes) | S-7 d11, d12, §6 | All validation before the transaction; atomic transaction | `tests/api/test_ac07_uploads.py::test_ac07_rejection_preserves_current_upload` |
| INV-11 | A successful upload atomically replaces the previous one with a greater id | S-7 d11 | Single transaction; AUTOINCREMENT | `tests/api/test_ac07_uploads.py::test_ac07_second_upload_replaces_with_new_id` |
| INV-12 | No upload is stored unless its request carried `ownershipConfirmed=true` | S-7 d6, d13; OQ-4 | VR-01 step 1, before the body is read | `tests/api/test_ac07_uploads.py::test_ac07_ownership_not_confirmed_422_not_stored` |
| INV-13 | `original_filename` is NULL for recordings and nonblank for uploads | S-7 d14, d15 | CHECK; filename sanitizer | `backend/tests/db/test_constraints.py::test_inv13_filename_by_source` |
| INV-14 | Recording duration is finite and ≥ 0, from decoded samples; recordings contain decodable audio | S-1 §5; OQ-6 | VR-02 steps 4 and 6; CHECK | `tests/api/test_ac01_recordings.py::test_ac01_invalid_recording_422_reasons` |
| INV-15 | Committed clips survive backend restarts | Final milestone scope | File-backed SQLite; commit before response | `tests/api/test_ac01_ac07_persistence.py::test_ac01_ac07_clips_survive_uvicorn_restart` |
| INV-16 | User ids are unique; display names nonblank | `clips.ts` `CurrentUser` | PK; CHECK; idempotent seed | `backend/tests/db/test_constraints.py::test_inv16_seed_idempotent` |
| INV-17 | `source`, `status`, and column storage types hold only valid values | This design | `STRICT`; CHECKs | `backend/tests/db/test_constraints.py::test_inv17_invalid_source_and_types_rejected` |
| INV-18 | A recording's `mime_type` is derived from its actual content and is one of `audio/webm`, `audio/ogg`, `audio/mp4`, `audio/wav`, `audio/mpeg` | OQ-6; AM-10 | VR-02 steps 4, 5, 7; DB CHECK; `Literal` | `tests/api/test_ac01_recordings.py::test_ac01_mime_derived_from_content_not_header`, `::test_ac01_declared_mime_mismatch_rejected`; `backend/tests/db/test_constraints.py::test_inv18_recording_mime_check` |

| Rule ID | Rule (request processing) | Planned enforcement | Planned verifying test |
|---|---|---|---|
| VR-01 | Upload validation order and error precedence (§4) | Ordered checks in `backend/app/api/uploads.py` | `tests/api/test_ac07_uploads.py::test_ac07_error_precedence` |
| VR-02 | Recording validation order; S-7 restrictions not applied (§4) | Ordered checks in `backend/app/api/recordings.py` | `tests/api/test_ac01_recordings.py::test_ac01_accepts_webm_and_longer_than_60s` |

### 8a. Planned API acceptance tests — root `tests/api/` (not created)

Black-box HTTP tests through `TestClient` against a temporary database, plus one test that restarts a real `uvicorn` subprocess. Every test name contains its AC IDs. Once committed, this folder is to be locked like `frontend/tests/acceptance/` (requires an AGENTS.md update).

| Test | Covers |
|---|---|
| `tests/api/test_ac01_recordings.py::test_ac01_completed_recording_saved_and_playable` | E6 201 → E7 returns it → E8 returns identical bytes, content-derived playable MIME, server-measured duration, status `unpublished` |
| `tests/api/test_ac07_uploads.py::test_ac07_valid_upload_saved_and_playable_unpublished` | E3 201 → E4 returns it → E8 returns identical bytes; normalized MIME, file name, duration 5.0, status `unpublished` |
| `test_ac07_uploads.py::test_ac07_accepts_mp3_wav_m4a_normalized_mime` | 201 per format; closes TW-001 at the API level |
| `test_ac07_uploads.py::test_ac07_validation_error_422` | 422 `VALIDATION_ERROR` (missing/empty `fileName`, non-boolean `ownershipConfirmed`) |
| `test_ac07_uploads.py::test_ac07_ownership_not_confirmed_422_not_stored` | 422 `OWNERSHIP_NOT_CONFIRMED`; INV-12 |
| `test_ac07_uploads.py::test_ac07_unsupported_declared_format_415` | 415 (`.ogg`, `.mp4`, no extension, conflicting declared MIME) |
| `test_ac07_uploads.py::test_ac07_file_too_large_413` | 413 at limit + 1 |
| `test_ac07_uploads.py::test_ac07_exact_size_limit_accepted` | 20,971,520 bytes accepted |
| `test_ac07_uploads.py::test_ac07_empty_body_400` | 400 `UPLOAD_FAILED` |
| `test_ac07_uploads.py::test_ac07_invalid_audio_422_reasons` | 422 `INVALID_AUDIO`: content mismatch, undecodable, mid-stream corruption, no audio stream, zero samples |
| `test_ac07_uploads.py::test_ac07_misleading_header_duration_uses_decoded_audio` | Header claims ≤ 60 s, 61 s of samples → 422 `DURATION_LIMIT` |
| `test_ac07_uploads.py::test_ac07_duration_limit_422_boundaries` | 60.00 s accepted; 60.04 s and 61 s → 422 `DURATION_LIMIT` |
| `test_ac07_uploads.py::test_ac07_error_precedence` | VR-01; closes TW-002 at the API level |
| `test_ac07_uploads.py::test_ac07_rejection_preserves_current_upload` | INV-10 for every rejection code, including injected storage failure |
| `test_ac07_uploads.py::test_ac07_second_upload_replaces_with_new_id` | INV-11 |
| `test_ac07_uploads.py::test_ac07_get_current_upload_404_when_none` | E4 404 |
| `test_ac07_uploads.py::test_ac07_delete_current_upload_idempotent_204` | E5 204 with and without a current upload |
| `test_ac01_recordings.py::test_ac01_declared_type_not_audio_415` | E6 415 |
| `test_ac01_recordings.py::test_ac01_recording_too_large_413` | E6 413 |
| `test_ac01_recordings.py::test_ac01_empty_recording_400` | E6 400 |
| `test_ac01_recordings.py::test_ac01_invalid_recording_422_reasons` | E6 422: undecodable, unsupported container, no samples |
| `test_ac01_recordings.py::test_ac01_accepts_webm_and_longer_than_60s` | VR-02 |
| `test_ac01_recordings.py::test_ac01_mime_derived_from_content_not_header` | INV-18 |
| `test_ac01_recordings.py::test_ac01_declared_mime_mismatch_rejected` | INV-18; 422 `CONTENT_FORMAT_MISMATCH` |
| `test_ac01_recordings.py::test_ac01_new_recording_replaces_previous` | INV-03 |
| `test_ac01_recordings.py::test_ac01_get_current_recording_404_when_none` | E7 404 |
| `test_ac01_ac07_audio.py::test_ac01_ac07_audio_bytes_roundtrip_identical` | INV-08 (WAV, MP3, M4A, WebM) |
| `test_ac01_ac07_audio.py::test_ac01_ac07_malformed_or_unknown_clip_id_404_never_422` | E8 404 |
| `test_ac01_ac07_audio.py::test_ac01_ac07_stored_hash_mismatch_returns_500` | E8 500 `STORAGE_FAILED` (injected corruption) |
| `test_ac01_ac07_errors.py::test_ac01_ac07_storage_failure_500_every_endpoint` | 500 `STORAGE_FAILED` on E1–E8 (fault injected through a dependency override) |
| `test_ac01_ac07_errors.py::test_ac01_ac07_internal_error_500_every_endpoint` | 500 `INTERNAL_ERROR` and the error shape |
| `test_ac01_ac07_errors.py::test_ac01_ac07_decoder_unavailable_503` | 503 on E1, E3, E6 (decoder path overridden) |
| `test_ac01_ac07_errors.py::test_ac01_ac07_decode_timeout_422` | 422 `DECODE_TIMEOUT` (tiny timeout override) |
| `test_ac01_ac07_basics.py::test_ac01_ac07_health_and_current_user` | E1, E2 200; INV-01 |
| `test_ac01_ac07_coexistence.py::test_ac01_ac07_recording_and_upload_coexist` | INV-03 |
| `test_ac01_ac07_persistence.py::test_ac01_ac07_clips_survive_uvicorn_restart` | INV-15 |

Every documented status code — 200, 201, 204, 400, 404, 413, 415, 422 (each code), 500 (`STORAGE_FAILED`, `INTERNAL_ERROR`), 503 — has at least one planned test. Fixtures (5 s, 60.00 s, 60.04 s, 61 s WAV; MP3; M4A; WebM/Opus; Ogg; corrupt; misleading-header; spoofed) will be generated locally with FFmpeg and their origin documented (S-7 decision 16).

### 8b. Planned characterization tests — root `tests/characterization/` (not created)

Written and run green against the **current** `frontend/src/data/clips.ts` before it is replaced with API calls. They record actual current behavior, not desired behavior.

File: `tests/characterization/clips.characterization.spec.ts`, executed in Chromium like the existing unit specs, through an additional project in `frontend/playwright.config.ts` with `testDir: "../tests/characterization"` (later implementation task) so `npm test` runs it.

| Category | Current behavior to characterize |
|---|---|
| Normal | `getCurrentUser()` returns `{ id: "user-1", displayName: "Demo User" }` as a fresh copy (mutating it does not affect later calls). `setUnpublishedClip(result, "tone.wav")` returns `{ ...result, id: "clip-N", ownerId: "user-1", fileName }` with the same `audio` Blob reference and `status: "unpublished"`; `getUnpublishedClip()` returns that same object; a second call replaces it with a strictly greater id; `removeUnpublishedClip()` makes it `null`. |
| Empty | Initial `getUnpublishedClip()` is `null`; `removeUnpublishedClip()` on an empty store does not throw and leaves `null` (the behavior E5's idempotency preserves); empty `fileName` `""` is stored as-is; an empty `Blob` is stored as-is. |
| Invalid | `durationSeconds` of NaN, −1, or 61, an unsupported `mimeType`, and a missing `status` are all accepted without validation; a non-string `fileName` is stored as given. |

Each case is labelled "current behavior". Intended divergences after replacement are recorded below and changed only through an approved task:

| Characterized behavior | Planned behavior after replacement | Reason |
|---|---|---|
| Functions are synchronous | Asynchronous (return Promises) | Network calls |
| Invalid duration/MIME/status accepted | Rejected server-side (VR-01) | INV-04, INV-05, INV-09 |
| Empty Blob or empty file name stored | Rejected (400 `UPLOAD_FAILED` / 422 `VALIDATION_ERROR`) | INV-07, INV-13 |
| `audio` is the same `File` reference | `audio` is a Blob with identical bytes fetched from E8 | AM-07 |
| Store cleared by page refresh | Store survives refresh and restart | AM-01, INV-15 |
| Ids from a per-page counter | Ids from database AUTOINCREMENT | INV-11 |

Additional (does not replace characterization): `tests/characterization/test_upload_verdict_parity.py` compares the server verdict with the frontend `uploadAudio` verdict on shared fixtures. Other non-acceptance tests: `backend/tests/unit/` (validator, filename sanitizer, `parse_clip_id`), `backend/tests/db/` (constraints), `backend/tests/property/` (hypothesis: random rejection sequences never change the stored row; accepted upload durations always in (0, 60]).

---

## 9. Playwright isolation strategy

A separate database per test run does not prevent interference between parallel tests within that run, because all tests share one upload slot and one recording slot. **Recommended: sequential execution with explicit state resets.**

- `frontend/playwright.config.ts` (later implementation task): `fullyParallel: false`, `workers: 1`; a second `webServer` entry starts `uvicorn` with a fresh temporary `YAPPIFY_DB_PATH` and `YAPPIFY_TEST_MODE=1`; Vite proxies `/api` to it.
- `YAPPIFY_TEST_MODE=1` registers `POST /api/test/reset` (deletes all clips, re-seeds the user). The route does not exist otherwise and is excluded from OpenAPI. Approved by the team on 2026-12-06; it must fail closed (no route registered when the flag is absent).
- The locked specs cannot change, so a setup project `reset` (`tests/e2e-setup/reset.setup.ts`) runs first and the `acceptance` project depends on it. AC-1 uses only the recording slot and AC-7 only the upload slot, and each locked file has one test, so one reset before that project suffices. Unlocked specs call the reset in `beforeEach` (approval needed when those files are edited).
- Cost: serial execution is slower than the current ~13 s with 4 workers.
- Rejected alternative: per-worker databases need one backend per worker and per-worker `/api` routing, which a single shared Vite proxy cannot provide.

---

## 10. Open items and risks

**Team-approved (2026-12-06):** OQ-1–OQ-12; AM-01–AM-11; the 50 MiB recording cap; the 120 s recording decode timeout; the `UNSUPPORTED_CONTAINER` rule; the test-mode reset endpoint; and the amendments ratified in `S-1.md` §5/§8 and `S-7.md` §8. **Still requiring separate authorization:** the protected-file updates listed in §2 (`AGENTS.md`, `README.md`, `.gitignore` — `.gitignore` was updated on 2026-12-06) and any future requirements lockfile.

**Carried-forward Milestone 2 findings addressed by this design (still unresolved until implemented and tested):** TW-001 and TW-002 (planned API tests in §8a), TW-012 (network and persistence tests).

**Risks:**
- Making `clips.ts` functions asynchronous breaks unlocked unit and integration tests that call them synchronously; those tests need approved updates.
- FFmpeg/FFprobe **9.1 or newer** must be installed on every machine and CI; the backend refuses to start without them at the floor — absent, not executable, or older all fail at boot (§11).
- Up to 50 MiB is held in memory per recording request.
- Server-measured and browser-measured durations can disagree near 60 s; the server value is authoritative (OQ-2).
- The serial end-to-end suite is slower.
- `.gitignore` is untracked; database files could be committed accidentally until it is fixed.
- Browser codec support differs from FFmpeg's; a server-accepted file may not play in every browser.

---

## 11. Contract v2 — integration of the team backend branch (2026-12-10)

Adopted from `yappify-ben-updates` (PR #1, commits `0fa53b8` backend, `be6c8d1` frontend). This
section records the changes that supersede §3, §5 and §7 where they disagree. Sections 1–10 stay
as the historical record of the shipped v1 contract; they were not rewritten.

### Identity

- `users.id` is a **UUIDv7 string** (was `INTEGER AUTOINCREMENT`, before that `TEXT 'user-1'`),
  with `username` unique, `display_name`, `created_at`, `last_login_at`. Every user-id column —
  `clips.owner_id`, `comments.user_id`, `likes.user_id`, `follows.follower_id`/`followed_id` — is
  the same `TEXT` type. UUIDv7 rather than v4: ids stay opaque but time-ordered, so inserts land at
  the end of the index instead of scattering across it.
- New accounts get a server-generated UUIDv7 (`db.new_user_id()`). Seed rows use fixed UUIDs so the
  demo identity is stable everywhere: `demo_user` is `0193b7c1-0001-7000-8000-000000000001`
  (`config.MOCK_USER_ID`), the `yappify` service account is
  `0193b7c1-0001-7000-8000-000000000002` (`seed.SERVICE_USER_ID`).
- `GET /api/users/me` returns `{"id": "<uuid>", "displayName": "Demo User"}`; it falls back to the
  seed user when no header is present.
- Databases created before this change are migrated on startup: each legacy id (`1`, `user-1`, `4`,
  …) maps to a stable UUID — legacy `1`/`user-1` becomes `MOCK_USER_ID`, anything else becomes
  `uuid5(NAMESPACE_URL, "yappify:user:<old id>")` — and the mapping is applied to clips, comments,
  likes and follows in one transaction (`db._migrate_existing_tables`).

### Authentication (interim)

- User-scoped endpoints accept `X-User-Id: <uuid>` and validate it against `users`
  (401 `UNAUTHORIZED` when missing, malformed, the ephemeral sentinel, or unknown). Path segments
  (`/api/users/{id}/…`) stay opaque strings: an unknown or malformed id is a `404`, never a `422`.
  Passwords remain out of scope.
- Endpoints that mutate user state (comments, likes, follows, user management, publish) require it.

### Changed response field

- Every clip response (`E3`, `E4`, `E6`, `E7`, and the new published-clip endpoints) carries
  `ownerId` as the user **UUID string**. `userId` in comments, likes and follows, and `id` in user
  responses, use the same type. All other clip fields keep their v1 names and meanings.

### Clip interaction summary

- Every published-clip response (`GET /api/clips`, `GET /api/users/{userId}/clips`,
  `GET /api/clips/{clipId}`, and `POST /api/clips`) carries `likeCount`, `commentCount` and
  `likedByMe`, so a feed card renders from the list it already fetched.
- `likeCount` and `commentCount` are `COUNT(*)` over `likes` and `comments`; they never depend on
  the caller. `likedByMe` is `false` unless the request carries a valid `X-User-Id`; a malformed or
  unknown header is `401`, never a silent `false`. `POST /api/clips` reports `0/0/false` for the
  row it just created.
- Rationale: a card previously needed two extra requests (all likes of a clip, plus a one-item
  comment page) to recover what the clip already implies, and derived the viewer's own like state
  from the first 100 likes — which reported "not liked" once that viewer's like fell past the page.
  Counts are computed with three indexed queries per page, independent of page size.
- `ownerId` above is now emitted by `ClipResponse`; before this change it shipped as `userId`,
  contradicting this section. The rename is the conformance fix, not a new field.

### Added resources

- `POST/GET/PATCH/DELETE /api/users`, `POST /api/users/login`.
- `POST/DELETE /api/users/{userId}/follow(s)`, follower/following lists.
- `POST/GET /api/clips/{clipId}/comments`, `GET /api/users/{userId}/comments`,
  `DELETE /api/comments/{commentId}`.
- `PUT/GET/DELETE /api/clips/{clipId}/likes` (idempotent since 2026-12-11; `POST` removed),
  `GET /api/users/{userId}/likes`, `DELETE /api/likes/{likeId}`.
- Published multi-clip uploads (`clips.source = 'clip'`, `status = 'published'`, `title` required,
  optional `description`/`transcript`): create, list (all or by user), get, delete.
- List endpoints are paginated (`page`, `pageSize`, default and maximum limits) and return
  `{items, page, pageSize, total, totalPages}`.

### Unchanged

- `E1`–`E8` keep their paths, request bodies, validation order (VR-01/VR-02), error envelope, and
  the single-slot semantics for `recording`/`upload` clips. Only `ownerId`'s type changed.

### Test impact (explicit, so the amendment is auditable)

- `tests/api/conftest.py::assert_valid_clip_common`: `ownerId` now asserts the integer mock user id.
- `tests/api/test_ac01_ac07_basics.py`: E2 body and the seeded `users` row now assert the v2 shape.
- No other assertion in `tests/api/` changed; the suite is 75/75 green against v2.
- A new tag `api-tests-v2` marks this state. The v1 tag `final-tests-locked` (`5efe650`) is **not**
  moved, so the v1 contract and its green run remain reproducible.

### OpenAPI

`docs/openapi.json` is regenerated from `app.openapi()` and re-pinned by
`backend/tests/unit/test_openapi_contract.py` (that pin was deleted on the source branch and is
restored here).

### Ephemeral likes for logged-out visitors (2026-12-11)

Lets an unauthenticated visitor like clips without creating an account, while keeping the backend
free of orphan rows.

**Reserved identity**

- One id, from the environment and stable across runs: `YAPPIFY_EPHEMERAL_USER_ID` (backend) and
  `VITE_EPHEMERAL_USER_ID` (client, baked at build). Both default to the nil UUID
  `00000000-0000-0000-0000-000000000000`.
- The value **must be a UUID**. `config.get_ephemeral_user_id()` raises on anything else, so a
  misconfiguration fails closed. User ids are server-generated UUIDv7 values, so no account can
  ever own the sentinel.
- `INV-L1`: the backend never stores a like owned by this id. Three independent barriers: the
  `X-User-Id` parser rejects the sentinel (`401`), `likes.user_id` has a foreign key to `users` so no
  such row can exist, and `db.ensure_like` / `db.import_likes` refuse the id explicitly
  (`403 FORBIDDEN`, "Ephemeral user ids cannot own stored likes.").

**Client store**

- `localStorage["yappify_ephemeral_likes_v1"]` holds records in exactly the server's `LikeResponse`
  shape: `{id, userId, clipId, createdAt}`. `userId` is the reserved id and `id` is a synthetic
  negative integer, so a record can never be confused with a stored like.
- A like is identified by `(clipId, userId)`, so a clip appears at most once.
- Nothing is sent to the backend while the visitor is logged out; the card shows the server count
  plus one local like.

**Conversion on sign-in**

- `POST /api/likes/import` — body `{clipIds: ["clip-1", ...]}` (1–200 entries), `X-User-Id`
  required. One atomic transaction; already-liked clips and unknown clip ids are counted as
  `skipped`, so the call is idempotent. Returns `{imported, skipped, likes[]}` (`200`).
  Errors: `401` missing/unknown user, `403` ephemeral id, `422` malformed body.
- The client imports its stored clips once per user, then purges the store. A failed import keeps
  the records and reports the failure, so a crashed sign-in never drops a like.

**Test impact (auditable)**

- New: `backend/tests/unit/test_ephemeral_likes.py` (config validation, `ensure_like` refusal,
  import idempotency, auth/malformed-body guards) and
  `frontend/tests/integration/ephemeral-likes.integration.spec.ts` (guest like, reload persistence,
  no backend write, conversion and purge on sign-in).
- `docs/openapi.json` regenerated and re-pinned (`/api/likes/import` added).

### Seeded demo content (2026-12-11)

The feed opens with one real clip so a logged-out visitor can try playback. It is not a special
case in the UI: there is no demo flag, badge, endpoint or response field, and the card is the same
`ClipResponse` every other clip uses.

- **Service account.** `backend/app/seed.py` upserts `users` row `username = "yappify"`, display
  name `Yappify`, with the fixed UUID `seed.SERVICE_USER_ID`. Seeding looks the row up by username,
  so it is safe on an existing database; a database migrated from integer ids keeps that account's
  mapped UUID instead of the constant, and everything still resolves by username.
- **Clip.** `source = 'clip'`, `status = 'published'`, title `oof`, description
  `The first sound on Yappify. #oof`, `audio/wav`, ~1.10 s, ~48 KiB. The bytes are synthesized with
  the standard library (two-syllable formant burst, seeded LCG noise) so the clip, its
  `durationSeconds` and its SHA-256 always agree; the earlier frontend data-URI asset and its
  generator were removed with the separate guest card.
- **Like.** One row in `likes` from the mock user (id 1), so the seeded clip arrives with
  `total: 1`. Re-seeding never duplicates it (`INSERT OR IGNORE`); re-seeding also re-creates the
  clip if it was deleted.
- **When.** `create_app()` runs `seed.ensure_demo_content()` after `db.init_db()`, and
  `POST /api/test/reset` runs it again after `db.reset_db()`. The clip is therefore a fixture: it
  survives every reset, so browser suites always start from a feed containing exactly one clip
  (`reset_db()` still deletes all other clips and users except id 1). Rows are re-created with new
  ids, so a test must find the demo clip by title, not by `clip-<n>`.

### Byte-range audio delivery (2026-12-11, supersedes the OQ-10 deferral)

OQ-10 deferred `Range` on `GET /api/clips/{clipId}/audio`, so every response was the complete body
with `200`, no `Accept-Ranges`, and `Cache-Control: no-store`. Measured consequence: a native
`<audio preload="metadata">` has no byte window to request, so the browser downloads an entire clip
(up to 20 MiB) just to read its duration — multiplied by every visible card in a scrollable feed,
with no cache reuse. With `preload="none"` the transfer drops to zero but the player reads `0:00`
until first play and cannot seek outside what it downloaded.

The contract now honours a **single** satisfiable range:

- `Range: bytes=<start>-<end>`, `bytes=<start>-`, `bytes=-<suffix>` → `206` with exactly those
  bytes, `Content-Range: bytes <start>-<end>/<total>`, matching `Content-Length`, and
  `Accept-Ranges: bytes`.
- No `Range` header → unchanged `200` with the complete body, exact `Content-Length`,
  `Cache-Control: no-store`. Integrity still verified against SHA-256 before any byte is served.
- Malformed, multi-range, zero-length suffix, reversed, or unsatisfiable ranges fall back to the
  complete `200` body; there is no `416`.

**Changed assertion (documented amendment, not a fix to make a test pass)**

- `tests/api/test_ac01_ac07_audio.py::test_ac01_ac07_audio_bytes_roundtrip_identical` previously
  asserted `200` plus the full payload for `Range: bytes=0-15`. It now asserts `206`, the 16-byte
  slice, `Content-Range: bytes 0-15/<total>`, and `Accept-Ranges: bytes`. The preceding no-Range
  block still pins the complete-body `200` path byte-for-byte.
- `backend/tests/unit/test_api_endpoints_coverage.py` carries the same two cases and was updated
  with it; `backend/tests/unit/test_audio_ranges.py` covers the parsing edges.
- Ratified by the operator on 2026-12-11: "If it forces a noticeable degradation then we have good
  reason to change the contract. I would like for the player to reflect the real duration."
  Recorded in `LEDGER.md` Entry 96.

### Idempotent like state (2026-12-11, supersedes the like verbs in "Added resources")

`POST /api/clips/{clipId}/likes` is removed. The caller's like is a single sub-resource addressed
by the authenticated user: `PUT` ensures it exists, `DELETE` ensures it does not. Both are
idempotent and both return the resulting state, so a client never needs a second read and a
repeated or retried request cannot produce a conflict.

- `PUT /api/clips/{clipId}/likes` — `201` when a like row was created, `200` when it already
  existed. Body: `{"likedByMe": true, "likeCount": <int>}`.
- `DELETE /api/clips/{clipId}/likes` — `200` whether or not a row was removed. Body:
  `{"likedByMe": false, "likeCount": <int>}`.
- `likeCount` is `COUNT(*)` over `likes` for that clip, read inside the same `BEGIN IMMEDIATE`
  transaction as the insert or delete, so the number describes the committed write instead of a
  second read that another writer could interleave.
- Errors for both: `401` missing, malformed, ephemeral or unknown `X-User-Id`; `404
  CLIP_NOT_FOUND` when the clip does not exist or is not a published clip; `500 STORAGE_FAILED`.
  `409 CONFLICT` and `404 LIKE_NOT_FOUND` no longer exist on this path.
- Unchanged: `GET /api/clips/{clipId}/likes`, `GET /api/users/{userId}/likes`,
  `DELETE /api/likes/{likeId}` (still `403`/`404` for another owner's like or a missing id),
  `POST /api/likes/import`, the `likes` table, `UNIQUE (user_id, clip_id)` and `INV-L1`.

Rationale: the like control is two-state, not a create/delete history. `POST` + `409` forced every
caller to infer "already liked" from an error and to keep a second copy of the count; `DELETE` +
`404` forced the same inference in reverse. Under the amended verbs the requested state *is* the
request, so a double click, a stale card or a retry after an unknown outcome converges on the
requested state, and the response is the single source of truth the UI renders.

**Test impact (auditable)**

- `backend/tests/unit/test_clips_comments_likes.py`: a duplicate like was `409`; it is now `200`
  with one row. Unlike was `204` then `404`; it is now `200` twice, and a missing clip is the only
  `404`. `POST` on the path is now `405`.
- `backend/tests/db/test_constraints.py` and `backend/tests/unit/test_ephemeral_likes.py` call
  `db.ensure_like` instead of the removed `db.create_like`; the `INV-L1` refusal is unchanged.
- `backend/tests/unit/test_openapi_contract.py` pins the new operations and their status sets;
  `docs/openapi.json` is regenerated.
- No `tests/api/` or `frontend/tests/acceptance/` assertion changes: neither suite covers likes.
- Ratified by the operator on 2026-12-11: "POST can be removed but please make sure all
  documentation and everything is cohesive after." The team's blanket approval was relayed by the
  operator ("The team is automatically approving me"); no teammate reviewed this text directly.
  Recorded in `docs/adr/0004-idempotent-like-state.md` and `LEDGER.md`.

### FFmpeg toolchain floor (2026-12-11, supersedes the §6 "verified version" note)

The contract named FFmpeg/FFprobe 9.1 as "verified" and left older versions untested. That was too
weak: Ubuntu 26.04 ships FFmpeg 8.0.1, and on it the validator rejects every browser recording.

Measured on one valid 9,318-byte WebM/Opus fixture, same bytes and same command: `ffmpeg
8.0.1-3ubuntu2` decodes **192,000 bytes** to mono s16le and **exits 0** — byte-for-byte the same
result as 9.1 — but writes `[opus @ …] Error parsing Opus packet header.` to stderr during the final
flush. `decode_audio_file` rejects any error-level stderr line (§6), so `validate_recording_audio`
returns `422 INVALID_AUDIO / UNDECODABLE` on 8.0.1 and `audio/webm 2.0` on 9.1. The decoder is not
misreading the file; the stderr rule turns a cosmetic log line into a rejection.

Amendment:

- **Prerequisite.** FFmpeg **and** FFprobe `>= 9.1` are required, not merely verified.
  `app.config.MIN_FFMPEG_VERSION` is the single source of truth; `audio_validation.
  assert_supported_toolchain()` runs in the application lifespan and refuses to start when a
  binary **reports** a version below the floor, naming the binary, the version found and the
  reason. This is the 8.0.x case: the version is stated, so it is refusable. *(Superseded by the
  follow-up below, which also refuses absence and a non-executable binary.)*
- **Runtime.** `check_decoders_available()` returns `503 DECODER_UNAVAILABLE` when a binary is
  missing, not executable, or reports a version below the floor, so `/api/health` and every audio
  route report the same condition.
- **Unknown versions.** A binary that reports no parseable version (a nightly `N-…` build) is
  treated as unknown and allowed, because it cannot be ordered against the floor. Only a stated
  old version is refused.
- **Unchanged.** The §6 rejection rule and every error code. Two assertions in `tests/api/` were
  later amended — see the follow-up below — because this change moves a refusal from request time
  to startup.

Ratified by the operator on 2026-12-11: "In order to overcome the older FFmpeg 8.0.x issue on
Ubuntu, requiring FFmpeg >=9.1 finds determination." Recorded in `LEDGER.md` Entry 119.

### FFmpeg toolchain floor, part 2 (2026-12-11): absence refuses startup

The floor above refused startup only when a binary **reported** an old version. A missing binary
was left to E1's `503`, and that concession existed solely because two frozen acceptance tests
start the application with a `PATH` that cannot satisfy the floor and require it to answer. Those
tests were asserting the liveness of an environment the contract no longer allows: a deployment
without FFmpeg/FFprobe at the floor cannot validate a single upload, so serving it is a
half-alive process, not a degraded one.

Amendment:

- **Startup.** The lifespan refuses to start when either binary is absent, is present but not
  executable, or reports a version below the floor (`audio_validation.toolchain_problem()` →
  `UnsupportedToolchain`, non-zero exit). Absence is a broken deployment, and failing at boot names
  the problem where the deployer reads it instead of leaving a server that returns 503 forever.
- **Runtime.** `check_decoders_available()` keeps returning `503 DECODER_UNAVAILABLE` and is now
  the path for a binary that disappears or loses its execute bit **after** boot — E1/E3/E6 still
  report the condition without a restart.
- **Unchanged.** An unparseable version (`N-…` nightly) remains unknown and allowed; the §6
  rejection rule, every error code, and every response shape are untouched.
- **Amended frozen tests.** `tests/api/test_ac01_ac07_errors.py::test_ac01_ac07_decoder_unavailable_503`
  now starts the app with an above-floor stub toolchain and then removes it (or clears its execute
  bit) before issuing the E1/E3/E6 requests: **the assertions are byte-identical** (503,
  `DECODER_UNAVAILABLE`, `details=None`), only the setup changed, because the precondition is now
  reached after boot rather than at boot.
  `::test_ac01_ac07_decode_timeout_422` keeps its 422 `INVALID_AUDIO`/`DECODE_TIMEOUT` assertions
  and only gains a stub `ffmpeg` that answers `-version` above the floor, so startup no longer
  spends the version-probe timeout before accepting it (startup accepted the old always-sleeping
  stub too, as unknown); decode still hangs. No test was weakened, skipped, deleted, or retried.

Ratified by the operator on 2026-12-11: "We had an environment drift that the tests haven't
accounted for, and now the tests are invalid due to testing irrelevant infrastructure." Recorded in
`LEDGER.md` Entry 120.

### Toolchain provisioning (2026-12-11)

The floor is enforced but no longer documented-only: `scripts/toolchain.sh` provisions it, and
`make install`, `run`, `test`, `demo`, `characterize` and the mutation targets all depend on the
`toolchain` target, so the command a reader runs already has a 9.1+ pair first on `PATH`.

- **Selection order.** A system pair at or above the floor is used unchanged. Otherwise a
  previously provisioned `.toolchain/ffmpeg/bin` is re-checked and reused. Otherwise the pinned
  static build is downloaded, verified against its SHA-256, and unpacked into `.toolchain/`.
- **Same bytes as CI.** The URL and digest are the immutable BtbN autobuild tag and digest the
  workflow pins, so a laptop, a teammate machine and a runner execute one binary. A mismatch aborts
  before anything is installed.
- **Not source.** `.toolchain/` is gitignored; the cache inside it makes re-provisioning offline.
  `YAPPIFY_FFMPEG_URL` / `YAPPIFY_FFMPEG_SHA256` accept a mirror or an offline copy, and
  `YAPPIFY_SKIP_TOOLCHAIN=1` defers entirely to whatever is on `PATH`.
- **Unchanged.** The floor, the startup refusal and the `503 DECODER_UNAVAILABLE` path are exactly
  as recorded above; provisioning only decides which binary reaches them. A system 8.0.x is
  shadowed rather than uninstalled, which is the Ubuntu 26.04 case.
