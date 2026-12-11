# ADR 0003: Run Automatic Transcription in One In-Process Worker with a SQLite Job Queue

- **Status:** accepted for planning (student reviewer, 2026-12-11); API contract additions pending team approval
- **Story:** S-11 (`docs/design/S-11.md`)

## Context

S-11 transcribes every saved clip with faster-whisper running locally. Inference on the `base` model
with CPU int8 takes seconds per clip and holds a model of an estimated 150–300 MB in memory, so it cannot
run inside the save request: recording, uploading, and playback must not wait for it. Jobs must survive
backend restarts and crashes. Transcription failures must never invalidate saved audio. The project runs
as a single FastAPI process on one machine with SQLite (ADR 0001) and has no message broker, and the team
does not want new infrastructure unless the requirements justify it.

## Options

| Option | Data Integrity | Response Time | Ease of Change |
| :--- | :--- | :--- | :--- |
| **A. FastAPI `BackgroundTasks`** | Low: jobs exist only in memory and are lost on restart, reload, or crash. Nothing records that a clip still needs transcribing. | Save responses return immediately, but N concurrent saves start N concurrent inferences, which can exhaust CPU and memory and slow every request. | Simplest to write, but restart recovery and a concurrency limit would have to be added later anyway. |
| **B. One daemon worker thread per process, with the `transcriptions` table as a durable queue** | High: each job is a row committed in SQLite, so restarts resume it. Claims are atomic and results are fenced by a claim token, clip id, and audio SHA-256. | Save responses return immediately. One job at a time with capped CPU threads, and the model is loaded once and reused. | No new infrastructure. The queue lives in the database, so moving the worker into its own process later needs no schema change. |
| **C. Separate worker process (`python -m app.transcription.worker`) reading the same table** | High, as B, plus a native crash in inference cannot stop the API. | As B. | A second process to start, document, supervise, and test, both in development and in Playwright's `webServer` setup. |
| **D. `ProcessPoolExecutor` from the API process** | Medium: in-flight futures are lost on restart unless backed by a table, which brings back B's queue. | Good isolation, but the model is loaded per pool process and audio arrays must be pickled between processes. | Complex lifecycle across reloads and shutdowns. |
| **E. Celery or RQ with Redis** | High, with retries built in. | Good. | Adds a broker service and a worker service. That is unjustified for one machine where SQLite already provides durability, and it would be another prerequisite for every teammate and the test harness. |

## Decision

We chose **Option B: a single daemon worker thread per backend process, using the `transcriptions`
SQLite table as a durable job queue.** The engine defaults to `off` and is enabled explicitly with
`YAPPIFY_TRANSCRIPTION_ENGINE=faster-whisper`. Redis and Celery are not introduced.

- **Decided by:** student reviewer (approval of the S-11 architecture, 2026-12-11)

## Consequences

### What gets easier
- **Durability without new infrastructure:** pending and in-progress jobs survive restarts. Startup
  recovery resets orphaned `processing` rows, and the backfill picks up clips saved before S-11 or while
  transcription was off.
- **Predictable resource use:** one job at a time, one model per process (loaded lazily on the first
  job, never per request), and bounded decoded audio (`YAPPIFY_TRANSCRIPTION_MAX_AUDIO_SECONDS`).
- **Failure isolation for saved audio:** enqueueing happens after the clip commits and cannot fail the
  save, and the worker never writes to `clips`.
- **Testability:** the engine sits behind a protocol, so automated tests use a deterministic fake engine
  and never run real inference.

### What gets harder (and future costs)
- **Shared process:** inference competes with request handling and FFmpeg validation for CPU and memory.
  `YAPPIFY_WHISPER_CPU_THREADS` limits this but does not remove it.
- **Native crashes are not isolated:** decoding runs in an `ffmpeg` subprocess, but CTranslate2 inference
  runs in the API process. A native crash there stops the API. A job that crashes the process repeatedly
  is marked `failed/INTERRUPTED` after `YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS`. If this happens in practice,
  Option C is the planned upgrade.
- **Soft inference timeout only:** elapsed time is checked between segments. A single blocked native call
  cannot be interrupted from Python and can overrun the timeout, or occupy the worker until the process
  restarts.
- **Single-process assumption:** startup recovery treats every `processing` row as orphaned. That is only
  correct when one process works the database, so `uvicorn --workers N` is unsupported. Supporting it
  would require leases with expiry.
- **Reload churn:** `uvicorn --reload` restarts interrupt the job in progress. It is recovered, but costs
  an attempt and repeated work.
- **Polling:** the UI polls for status (every 2 s, backing off to 10 s) instead of receiving pushes, which
  adds small, repeated requests while jobs are pending.
