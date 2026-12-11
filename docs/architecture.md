# Yappify Architecture

Status: describes the merged v2 system (2026-12-10). `docs/backend-design.md` §11 is the
authoritative contract; §1–§10 record the v1 contract it supersedes.

## Shape

Single-page React app (Vite) ⇄ `/api` proxy ⇄ FastAPI routers ⇄ one SQLite file. Audio bytes live
in the `clips` BLOB column; nothing is written to disk outside the database (FFmpeg reads a
temporary copy that is deleted in `finally`).

```
App.tsx (tab shell: Home, Feed, Swipe, Upload, My Clips, Search, Profiles)
  ├─ context/AuthContext      X-User-Id identity, cached users, following set
  ├─ context/AlertContext     toast/alert surface
  ├─ data/api.ts              typed client: users, clips, comments, likes, follows, uploads
  └─ components/*             view + clip UI (PublishClipForm, ClipCard, ClipComments, ...)
        │  fetch("/api/...")
        ▼
FastAPI: app/api/{system,users,clips,interactions,follows,uploads,recordings}.py
  ├─ deps.py                  require_current_user / optional_current_user, pagination
  ├─ audio_validation.py      FFprobe container check + strict FFmpeg decode + sample duration
  ├─ db.py                    STRICT schema, atomic repositories, SHA-256 read-back
  └─ errors.py                { error: { code, message, details } } envelope
        │
        ▼
backend/data/yappify.db        users, clips, comments, likes, follows
```

## Publish flow (the v2 write path)

1. `PublishClipForm` accepts a file or records one. Recording is converted to WAV in the browser
   (`audio/wavEncode.ts`); the S-7 ownership checkbox (`d13`) gates file uploads only.
2. `audio/upload.ts` runs the browser pre-checks (permitted extension/declared MIME, 20 MB, a
   readable byte, decodability, ≤ 60 s) so most rejects never leave the page.
3. `data/api.ts::uploadPublishedClip` sends multipart `POST /api/clips` with `X-User-Id`.
4. `deps.require_current_user` resolves the header against `users`; `api/clips.py` re-checks the
   bytes with FFprobe/FFmpeg, measures duration from decoded samples, and rejects with the shared
   error envelope.
5. `db.create_clip` inserts inside `BEGIN IMMEDIATE`, reads the row back, and verifies the stored
   SHA-256 before `COMMIT`.
6. The response lands in My Clips and the Feed; the audio element streams
   `GET /api/clips/{id}/audio`, which re-verifies the stored digest before serving.

## Identity

`X-User-Id: <uuid>` is validated against `users` on every user-scoped endpoint; `GET
/api/users/me` falls back to the seeded demo user (`0193b7c1-0001-7000-8000-000000000001`,
`demo_user`). Passwords are out of scope — this is course-demo authentication, not production auth.

## Key quality attributes

1. **Data integrity.** Format, size, decodability and duration are checked on the server before a
   row is written; the stored digest is verified on read-back and on every audio serve, so a
   corrupted write or read surfaces as `500 STORAGE_FAILED` instead of bad audio. A rejected
   upload leaves the previous state untouched.
2. **Response time.** Client pre-checks and metadata loading (`preload="metadata"`, bounded by
   `METADATA_TIMEOUT_MS`) keep rejections local; playback uses `blob:` URLs, so pressing play does
   not wait on a server round-trip.
3. **Ease of change.** All HTTP lives in `data/api.ts`; components never touch SQLite or URL
   strings directly. Adding a story means a router, a client function and a view.

## Automatic transcription (S-11, optional)

Design: `docs/design/S-11.md`, ADR 0003; API: `docs/design/S-11-api-contract-proposal.md` (proposed,
awaiting team ratification into `docs/backend-design.md`).

```
save route (uploads / recordings / clips) ──COMMIT──► deps.notify_clip_saved ──► transcriptions row "pending"
                                                                                     │ wake
lifespan ─► TranscriptionService (app/transcription/service.py): one daemon worker thread
              claim (token) ─► verify SHA-256 ─► audio.py: ffmpeg → bounded 16 kHz PCM
              ─► engine.py: faster-whisper (lazy import, cached model) | fake.py (tests)
              ─► fenced write (token + clip digest must still match)
GET/POST /api/clips/{clipId}/transcription (app/api/transcriptions.py) ◄── TranscriptionPanel.tsx polls
```

- Off by default (`YAPPIFY_TRANSCRIPTION_ENGINE=off`): no worker, no jobs, status `disabled`. The
  optional packages (`backend/requirements-transcription.txt`) are only needed when enabled.
- The queue is the `transcriptions` table (one row per clip, `ON DELETE CASCADE`), so jobs survive
  restarts: startup recovers orphaned `processing` rows, removes rows whose digest no longer matches,
  and backfills clips without a row. No Redis or Celery.
- The audio is only read; validation stays on the FFmpeg/FFprobe command line (PyAV is unused).
- `db.py` serializes raw SQLite open/close calls because SQLite 3.51.0–3.51.1 can deadlock when one
  thread opens the database while another closes it (fixed upstream in 3.51.2).

## Diagrams

`docs/architecture.png` and `docs/architecture-slide.png` are the v1 milestone artifacts (single
page, E1–E8 only). They are kept as submission evidence and are **not** updated for v2; this file
is the current description.
