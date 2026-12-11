"""TranscriptionService: durable SQLite queue plus one background worker (docs/design/S-11.md §6, ADR 0003).

Holds no SQL (all queries live in ``app.db``) and no HTTP types. Saving audio never depends on this
service: ``enqueue_after_save`` swallows and logs every error.
"""

from __future__ import annotations

import hashlib
import logging
import threading
import time
from pathlib import Path

from app import db
from app.config import Settings
from app.transcription.audio import decode_to_pcm
from app.transcription.engine import JobAbandoned, TranscriptionEngine, TranscriptionError, TranscriptResult

logger = logging.getLogger(__name__)

IDLE_POLL_SECONDS = 30.0
ERROR_BACKOFF_SECONDS = 1.0
JOIN_TIMEOUT_SECONDS = 5.0


class TranscriptionService:
    def __init__(self, settings: Settings, engine: TranscriptionEngine | None) -> None:
        self._settings = settings
        self._db_path: Path = settings.db_path
        self.engine = engine
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._generation = 0  # bumped by abandon_current(); a job from an older generation writes nothing
        self._generation_lock = threading.Lock()
        self._thread: threading.Thread | None = None

    @property
    def enabled(self) -> bool:
        return self.engine is not None

    # ----- lifecycle -------------------------------------------------------------------------------

    def start(self) -> None:
        """Recovery → integrity sweep → backfill, then start the worker (§6.3). No model is loaded here."""
        if not self.enabled or self._thread is not None:
            return
        try:
            requeued, interrupted = db.recover_transcriptions(
                self._db_path, max_attempts=self._settings.transcription_max_attempts
            )
            swept = db.sweep_stale_transcriptions(self._db_path)
            queued = db.backfill_transcriptions(self._db_path)
            logger.info(
                "Transcription startup: %d requeued, %d interrupted, %d stale removed, %d backfilled",
                requeued, interrupted, swept, queued,
            )
        except Exception:
            logger.exception("Transcription startup recovery failed; the worker will retry on its next pass")
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="yappify-transcription", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = JOIN_TIMEOUT_SECONDS) -> None:
        """Stop the worker. A native call that outlives the join is fenced by its claim token (§6.6)."""
        self._stop.set()
        self._wake.set()
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(timeout)
            if thread.is_alive():
                logger.warning("Transcription worker still busy after %.1fs; its result will be discarded", timeout)

    def wake(self) -> None:
        self._wake.set()

    def abandon_current(self) -> None:
        """Abandon the in-flight job (test reset). Its write would be fenced anyway; this stops it early."""
        with self._generation_lock:
            self._generation += 1
        self._wake.set()

    # ----- called by routes -----------------------------------------------------------------------

    def enqueue_after_save(self, clip_id: int) -> None:
        """Queue a just-committed clip. Never raises: saving audio must not depend on transcription."""
        if not self.enabled:
            return
        try:
            db.enqueue_transcription(self._db_path, clip_id=clip_id)
            self._wake.set()
        except Exception:
            logger.exception("Could not queue transcription for clip %s; backfill will retry", clip_id)

    def request(self, clip_id: int) -> tuple[db.TranscriptionRecord | None, str | None]:
        """T2: create a missing job or reset a failed one. Caller must check ``enabled`` first."""
        record, conflict = db.request_transcription(self._db_path, clip_id=clip_id)
        if record is not None:
            self._wake.set()
        return record, conflict

    # ----- worker ---------------------------------------------------------------------------------

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self._wake.clear()
                job = db.claim_next_transcription(self._db_path)
                if job is None:
                    # Idle: repair missed enqueues (§6.1, §6.3), then sleep until woken.
                    if db.backfill_transcriptions(self._db_path):
                        continue
                    self._wake.wait(IDLE_POLL_SECONDS)
                    continue
                self._process(job)
            except Exception:
                logger.exception("Transcription worker pass failed")
                self._stop.wait(ERROR_BACKOFF_SECONDS)

    def _process(self, job: db.TranscriptionJob) -> None:
        with self._generation_lock:
            generation = self._generation

        def should_stop() -> bool:
            return self._stop.is_set() or self._generation != generation

        try:
            result = self._transcribe(job, should_stop)
        except JobAbandoned:
            logger.info("Transcription of clip %s abandoned (shutdown or reset)", job.clip_id)
            return
        except TranscriptionError as exc:
            if should_stop():
                return
            logger.warning("Transcription of clip %s failed: %s", job.clip_id, exc)
            if not db.fail_transcription(self._db_path, job, error_code=exc.code):
                logger.info("Discarded stale failure for clip %s", job.clip_id)
            return
        except Exception:
            if should_stop():
                return
            logger.exception("Unexpected transcription error for clip %s", job.clip_id)
            db.fail_transcription(self._db_path, job, error_code="INFERENCE_FAILED")
            return

        if result is None or should_stop():
            return
        model = self.engine.model_name if self.engine is not None else ""
        written = db.complete_transcription(
            self._db_path,
            job,
            text=result.text,
            no_speech=result.no_speech,
            language=result.language,
            language_probability=result.language_probability,
            model=model,
        )
        if not written:
            logger.info("Discarded stale transcription for clip %s (replaced, deleted or reclaimed)", job.clip_id)

    def _transcribe(self, job: db.TranscriptionJob, should_stop) -> TranscriptResult | None:  # type: ignore[no-untyped-def]
        assert self.engine is not None
        stored = db.get_job_audio(self._db_path, clip_id=job.clip_id)
        if stored is None:
            return None  # clip deleted; its row went with it (cascade)
        if stored.sha256 != job.audio_sha256:
            # The clip digest changed after the claim (manual data change): drop the stale row so the
            # next backfill requeues the clip with its current digest (§6.6).
            db.sweep_stale_transcriptions(self._db_path)
            return None
        if hashlib.sha256(stored.audio).hexdigest() != stored.sha256:
            raise TranscriptionError("AUDIO_INTEGRITY", "stored audio does not match its SHA-256")
        if stored.duration_seconds > self._settings.transcription_max_audio_seconds:
            raise TranscriptionError("AUDIO_TOO_LONG", f"{stored.duration_seconds}s stored duration")

        pcm = decode_to_pcm(
            stored.audio,
            max_seconds=self._settings.transcription_max_audio_seconds,
            timeout_seconds=self._settings.transcription_decode_timeout_seconds,
            should_stop=should_stop,
        )
        del stored  # release the BLOB copy before inference (§6.4)
        deadline = time.monotonic() + self._settings.transcription_timeout_seconds
        return self.engine.transcribe(pcm, should_stop=should_stop, deadline=deadline)
