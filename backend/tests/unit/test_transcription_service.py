"""Unit tests for TranscriptionService (docs/design/S-11.md §6.1–§6.6). Fake engine only; requires ffmpeg."""

from __future__ import annotations

import io
import logging
import math
import shutil
import sqlite3
import struct
import sys
import threading
import time
import wave
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db  # noqa: E402
from app.config import Settings  # noqa: E402
from app.transcription.engine import TranscriptionError, TranscriptResult  # noqa: E402
from app.transcription.fake import DEFAULT_FAKE_TEXT, FakeEngine, FakeOutcome  # noqa: E402
from app.transcription.service import TranscriptionService  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not on PATH")


def _wav(seconds: float = 1.0, *, silent: bool = False) -> bytes:
    rate = 16_000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(
            b"".join(
                struct.pack("<h", 0 if silent else int(9000 * math.sin(2 * math.pi * 440 * i / rate)))
                for i in range(int(seconds * rate))
            )
        )
    return buf.getvalue()


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "svc.db"
    db.init_db(path)
    return path


def _settings(db_path: Path, **overrides: Any) -> Settings:
    base = Settings(db_path, True, 10.0, 30.0, 30.0, transcription_engine="fake")
    return replace(base, **overrides)


def _save(db_path: Path, audio: bytes | None = None, *, duration: float = 1.0, source: str = "upload") -> int:
    record = db.replace_clip(
        db_path,
        source=source,  # type: ignore[arg-type]
        mime_type="audio/wav",
        original_filename="a.wav" if source == "upload" else None,
        duration_seconds=duration,
        audio=audio if audio is not None else _wav(),
    )
    return record.id


# The worker polls on a background thread, so this wait has to survive a loaded box: a
# mutation run (or any parallel suite) starves it well past 15 s, and a starved worker
# is indistinguishable from a real failure. The poll still returns as soon as the row
# reaches a terminal state, so the generous ceiling costs nothing on an idle machine.
def _wait(db_path: Path, clip_id: int, statuses: set[str], timeout: float = 60) -> db.TranscriptionRecord:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        record = db.get_transcription(db_path, clip_id=clip_id)
        if record is not None and record.status in statuses:
            return record
        time.sleep(0.02)
    raise AssertionError(f"clip {clip_id} never reached {statuses}: {db.get_transcription(db_path, clip_id=clip_id)}")


@pytest.fixture()
def running():
    services: list[TranscriptionService] = []

    def _start(service: TranscriptionService) -> TranscriptionService:
        services.append(service)
        service.start()
        return service

    yield _start
    for service in services:
        service.stop()


def test_disabled_service_never_enqueues(db_path: Path) -> None:
    service = TranscriptionService(_settings(db_path), None)
    assert not service.enabled
    service.start()  # no worker
    service.enqueue_after_save(_save(db_path))
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM transcriptions").fetchone()[0] == 0
    service.stop()


def test_enqueue_and_complete(db_path: Path, running) -> None:
    service = running(TranscriptionService(_settings(db_path), FakeEngine()))
    clip_id = _save(db_path)
    service.enqueue_after_save(clip_id)
    record = _wait(db_path, clip_id, {"completed"})
    assert record.text == DEFAULT_FAKE_TEXT and record.model == "fake" and record.attempts == 1


def test_enqueue_failure_is_swallowed(db_path: Path, monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    service = TranscriptionService(_settings(db_path), FakeEngine())

    def boom(*_a: Any, **_k: Any) -> bool:
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(db, "enqueue_transcription", boom)
    with caplog.at_level(logging.ERROR):
        service.enqueue_after_save(_save(db_path))  # must not raise
    assert "backfill will retry" in caplog.text


def test_missed_enqueue_repaired_by_backfill(db_path: Path, running, monkeypatch) -> None:
    from app.transcription import service as service_mod

    monkeypatch.setattr(service_mod, "IDLE_POLL_SECONDS", 0.1)
    clip_id = _save(db_path)  # saved with no enqueue (e.g. engine was off, or enqueue failed)
    running(TranscriptionService(_settings(db_path), FakeEngine()))
    assert _wait(db_path, clip_id, {"completed"}).status == "completed"
    later = _save(db_path, source="recording")  # idle worker pass backfills without an enqueue call
    assert _wait(db_path, later, {"completed"}).status == "completed"


def test_silent_clip_completes_with_no_speech(db_path: Path, running) -> None:
    service = running(TranscriptionService(_settings(db_path), FakeEngine()))
    clip_id = _save(db_path, _wav(silent=True))
    service.enqueue_after_save(clip_id)
    record = _wait(db_path, clip_id, {"completed"})
    assert record.no_speech and record.text == "" and record.language is None


def test_corrupted_audio_fails_integrity_without_touching_clip(db_path: Path, running) -> None:
    clip_id = _save(db_path)
    with sqlite3.connect(db_path) as conn:
        original = conn.execute("SELECT audio, sha256 FROM clips WHERE id = ?", (clip_id,)).fetchone()
        corrupted = bytearray(original[0])
        corrupted[-1] ^= 0xFF  # same length (CHECK), different bytes: simulated storage corruption
        conn.execute("UPDATE clips SET audio = ? WHERE id = ?", (bytes(corrupted), clip_id))
    running(TranscriptionService(_settings(db_path), FakeEngine()))
    record = _wait(db_path, clip_id, {"failed"})
    assert record.error_code == "AUDIO_INTEGRITY"
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT audio, sha256 FROM clips WHERE id = ?", (clip_id,)).fetchone() == (
            bytes(corrupted),
            original[1],
        )


def test_stored_duration_over_limit_fails_without_decoding(db_path: Path, running, monkeypatch) -> None:
    from app.transcription import service as service_mod

    monkeypatch.setattr(service_mod, "decode_to_pcm", lambda *a, **k: pytest.fail("decoded"))
    clip_id = _save(db_path, duration=120.0, source="recording")
    running(TranscriptionService(_settings(db_path, transcription_max_audio_seconds=60.0), FakeEngine()))
    assert _wait(db_path, clip_id, {"failed"}).error_code == "AUDIO_TOO_LONG"


def test_decoded_audio_over_limit_fails(db_path: Path, running) -> None:
    clip_id = _save(db_path, _wav(3.0), duration=0.5)  # stored duration disagrees with the audio
    running(TranscriptionService(_settings(db_path, transcription_max_audio_seconds=1.0), FakeEngine()))
    assert _wait(db_path, clip_id, {"failed"}).error_code == "AUDIO_TOO_LONG"


class _ExplodingEngine:
    model_name = "boom"

    def transcribe(self, pcm: Any, **_k: Any) -> TranscriptResult:
        raise ValueError("unexpected")


def test_unexpected_engine_error_maps_to_inference_failed(db_path: Path, running) -> None:
    clip_id = _save(db_path)
    running(TranscriptionService(_settings(db_path), _ExplodingEngine()))
    assert _wait(db_path, clip_id, {"failed"}).error_code == "INFERENCE_FAILED"


def test_soft_timeout_fails_with_timeout(db_path: Path, running) -> None:
    engine = FakeEngine()
    engine.script([FakeOutcome(delay_seconds=1.0)])
    clip_id = _save(db_path)
    running(TranscriptionService(_settings(db_path, transcription_timeout_seconds=0.2), engine))
    assert _wait(db_path, clip_id, {"failed"}).error_code == "TIMEOUT"


def test_stop_mid_job_writes_nothing(db_path: Path) -> None:
    engine = FakeEngine()
    engine.script([FakeOutcome(delay_seconds=30)])
    clip_id = _save(db_path)
    service = TranscriptionService(_settings(db_path), engine)
    service.start()
    _wait(db_path, clip_id, {"processing"})
    started = time.monotonic()
    service.stop()
    assert time.monotonic() - started < 3
    time.sleep(0.2)
    assert db.get_transcription(db_path, clip_id=clip_id).status == "processing"  # left for recovery


def test_abandon_current_job_writes_nothing_and_worker_continues(db_path: Path, running) -> None:
    engine = FakeEngine()
    engine.script([FakeOutcome(text="SHOULD NOT BE WRITTEN", delay_seconds=30)])
    first = _save(db_path)
    service = running(TranscriptionService(_settings(db_path), engine))
    _wait(db_path, first, {"processing"})
    # "processing" is written before the decode, so it does not prove the engine has the job:
    # abandoning before transcribe() leaves the scripted outcome for the next job to consume.
    assert engine.entered.wait(5), "worker never reached the engine"
    service.abandon_current()
    time.sleep(0.3)
    assert db.get_transcription(db_path, clip_id=first).status == "processing"
    second = _save(db_path, source="recording")
    service.enqueue_after_save(second)
    assert _wait(db_path, second, {"completed"}).text == DEFAULT_FAKE_TEXT


def test_result_for_replaced_clip_is_discarded(db_path: Path, running) -> None:
    gate = threading.Event()

    class _GatedEngine:
        model_name = "gated"

        def transcribe(self, pcm: Any, **_k: Any) -> TranscriptResult:
            gate.wait(10)
            return TranscriptResult("OLD", False, "en", 0.9)

    first = _save(db_path)
    service = running(TranscriptionService(_settings(db_path), _GatedEngine()))
    _wait(db_path, first, {"processing"})
    second = _save(db_path, _wav(2.0))  # replaces the upload slot; cascade removes the first row
    service.enqueue_after_save(second)
    gate.set()
    record = _wait(db_path, second, {"completed"})
    assert record.text == "OLD"  # the gated engine answers the same for the new clip …
    assert db.get_transcription(db_path, clip_id=first) is None  # … but nothing was attached to the old id
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT clip_id FROM transcriptions").fetchall() == [(second,)]


def test_startup_recovers_sweeps_and_backfills(db_path: Path, running) -> None:
    stuck = _save(db_path)
    db.enqueue_transcription(db_path, clip_id=stuck)
    assert db.claim_next_transcription(db_path) is not None  # left "processing" by a crashed process
    stale = _save(db_path, source="recording")
    db.enqueue_transcription(db_path, clip_id=stale)
    with sqlite3.connect(db_path) as conn:
        conn.execute("UPDATE transcriptions SET audio_sha256 = ? WHERE clip_id = ?", ("0" * 64, stale))
    running(TranscriptionService(_settings(db_path), FakeEngine()))
    assert _wait(db_path, stuck, {"completed"}).attempts == 2
    assert _wait(db_path, stale, {"completed"}).attempts == 1  # swept, then backfilled afresh


def test_startup_failure_is_logged_and_worker_still_runs(db_path: Path, running, monkeypatch, caplog) -> None:
    def boom(*_a: Any, **_k: Any) -> Any:
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(db, "recover_transcriptions", boom)
    clip_id = _save(db_path)
    with caplog.at_level(logging.ERROR):
        running(TranscriptionService(_settings(db_path), FakeEngine()))
    assert "startup recovery failed" in caplog.text
    assert _wait(db_path, clip_id, {"completed"}).status == "completed"


def test_request_wakes_worker_for_failed_job(db_path: Path, running) -> None:
    engine = FakeEngine()
    engine.script([FakeOutcome(fail_with="INFERENCE_FAILED")])
    clip_id = _save(db_path)
    service = running(TranscriptionService(_settings(db_path), engine))
    assert _wait(db_path, clip_id, {"failed"}).error_code == "INFERENCE_FAILED"
    record, conflict = service.request(clip_id)
    assert conflict is None and record is not None and record.status == "pending"
    assert _wait(db_path, clip_id, {"completed"}).attempts == 1
    _record, conflict = service.request(clip_id)
    assert conflict == "completed"


def test_engine_error_codes_pass_through(db_path: Path, running) -> None:
    class _Unavailable:
        model_name = "x"

        def transcribe(self, pcm: Any, **_k: Any) -> TranscriptResult:
            raise TranscriptionError("ENGINE_UNAVAILABLE", "no model")

    clip_id = _save(db_path)
    running(TranscriptionService(_settings(db_path), _Unavailable()))
    assert _wait(db_path, clip_id, {"failed"}).error_code == "ENGINE_UNAVAILABLE"
