# ADR 0001: Store Clip Metadata and Audio BLOBs in SQLite

- **Status:** accepted

## Context

In the current frontend-only build, `frontend/src/data/clips.ts` holds `UnpublishedClip` records in browser memory, so uploaded or recorded clips disappear on page refresh. Once the Python/FastAPI `backend/` is scaffolded (per `AGENTS.md`), Yappify needs persistent storage for both structured relational metadata (clip ID, owner ID, duration, normalized MIME type, publication status, captions, tags, likes, follows, and creator profiles) and binary audio payloads (up to 20 MB / 60 seconds per clip in MP3, WAV, M4A, or recorded browser audio formats).

The storage design must balance atomic consistency between metadata and audio bytes, acceptable upload/playback response time for a CS 690 single-server deployment, and low setup/maintenance friction for local development and automated tests.

## Options

| Option | Data Integrity | Response Time | Ease of Change |
| :--- | :--- | :--- | :--- |
| **A. SQLite for metadata + local filesystem directory for audio bytes** | High for relational constraints in SQLite; requires extra cleanup/coordination so database rows and files on disk never drift out of sync on failed uploads or deletes. | Fast: SQLite handles small metadata queries locally, and FastAPI streams audio bytes directly from disk with HTTP range support. | High: zero external cloud setup (`uvicorn app.main:app` works locally), and file storage can later be swapped behind a storage interface. |
| **B. SQLite storing audio BLOBs directly inside table rows** | Highest atomicity: metadata and audio bytes commit or roll back together inside a single ACID SQLite transaction with no orphaned files. | Good for small/medium traffic on a single server, though large (up to 20 MB) BLOB reads/writes increase database file size and lock contention under concurrent uploads. | Simple for initial scaffolding (one database file, one backup target, easy `pytest` isolation), though migrating BLOBs out to object storage later requires a data migration. |
| **C. PostgreSQL + external object storage (e.g., S3-compatible bucket)** | Very high: ACID relational metadata plus durable managed object storage. | Adds network hops to external object storage (unless using signed URLs), though scales well for high concurrency. | Lower for a single-semester project: requires external credentials, bucket provisioning, and local emulators/mocks for fresh clones and tests. |

## Decision

We chose **Option B: SQLite storing audio BLOBs directly inside table rows**.

- **Decided by:** Ben

## Consequences

### What gets easier
- **Atomic writes and deletes:** Clip metadata and its audio binary payload are inserted, updated, or deleted in a single SQLite transaction, eliminating partial-write states or orphaned audio files on disk.
- **Zero-dependency persistence setup:** Both local development (`uvicorn app.main:app --reload`) and `pytest` integration tests only need a single SQLite file (or temporary test DB) without managing filesystem upload directories or external cloud buckets.

### What gets harder (and future costs)
- **Database growth and lock contention:** Storing up to 20 MB audio BLOBs inside SQLite rows increases database file size quickly and can cause write-lock contention or memory pressure when multiple users upload or stream clips concurrently.
- **Future migration cost:** If Yappify outgrows a single SQLite file (for example, to support CDN/object storage or horizontal scaling), the team will pay the cost of writing a migration script to extract existing BLOBs to external storage and updating the FastAPI download/streaming endpoints.
