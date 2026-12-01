# ADR 0002: Enforce Audio Upload Rules on Both Client and FastAPI Backend

- **Status:** accepted

## Context

In the current frontend build, `frontend/src/audio/upload.ts` (`uploadAudio`) enforces Story S-7 upload rules before storing an `UnpublishedClip`: ownership/permission confirmation, supported audio format and MIME type (MP3, WAV, or M4A), maximum file size (20 MB), byte readability, browser codec decodability, and maximum unrounded duration (60 seconds).

Once the Python/FastAPI `backend/` is scaffolded to accept clip uploads over HTTP and persist them to SQLite, trusting client-side validation alone would allow malformed, oversized, or unconfirmed payloads from direct API calls or modified clients to enter the database. Conversely, removing client-side checks would force creators to upload up to 20 MB over the network before discovering a simple format or duration error.

## Options

| Option | Data Integrity | Response Time | Ease of Change |
| :--- | :--- | :--- | :--- |
| **A. Dual enforcement: client pre-validation + authoritative FastAPI server validation** | Highest: invalid, oversized, or unconfirmed files are rejected at the API boundary before reaching SQLite, even if requests bypass the UI. | Fast: bad files fail immediately in the browser (`uploadAudio`) without wasting upload bandwidth; valid files incur only a brief server check before saving. | Moderate: shared limits and allowed formats (`20 MB`, `60 s`, MP3/WAV/M4A) must stay synchronized between `frontend/src/audio/constants.ts` and `backend/`. |
| **B. Server-side validation only (FastAPI validates; remove client checks)** | High: a single authoritative check on the server protects persisted state. | Slow on errors: users must wait for up to 20 MB to upload over HTTP before learning a clip exceeds 60 seconds or uses an unsupported format. | High for rule edits (one backend location), but breaks/invalidates existing frontend validation behavior and tests in `frontend/tests/`. |
| **C. Client-side validation only (FastAPI trusts incoming uploads)** | Low: direct HTTP requests or tampered clients can persist corrupt, oversized, or unconfirmed audio. | Fastest upload path on the server (no server-side file inspection). | High initially, but expensive to fix later once invalid records are already stored in SQLite. |

## Decision

We chose **Option A: Dual enforcement (client pre-validation in `frontend/src/audio/upload.ts` plus authoritative re-validation in the FastAPI backend)**.

- **Decided by:** Ben

## Consequences

### What gets easier
- **Immediate user feedback:** Creators continue to get instant client-side validation errors for unsupported formats, > 20 MB files, unreadable audio, or > 60-second clips before any network transfer starts, while preserving existing frontend unit and acceptance tests.
- **Protected database state:** The FastAPI backend acts as an authoritative gatekeeper, ensuring every persisted clip in SQLite satisfies ownership confirmation, format, size, and duration invariants regardless of how the request was sent.

### What gets harder (and future costs)
- **Rule duplication across frontend and backend:** Limits and format definitions (`MAX_UPLOAD_BYTES`, `MAX_CLIP_DURATION`, supported MIME types/extensions) must be maintained in both TypeScript (`frontend/src/audio/constants.ts`) and Python (`backend/`).
- **Future maintenance and server-side inspection cost:** Whenever an upload limit or supported codec changes, the team must update and test both layers together, and the backend will incur CPU/memory overhead to inspect uploaded audio headers and duration before committing to SQLite.
