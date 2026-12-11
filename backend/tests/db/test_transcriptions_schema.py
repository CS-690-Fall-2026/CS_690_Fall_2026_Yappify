"""S-11 `transcriptions` schema, migration, cascade and fencing tests (docs/design/S-11.md §5–§6)."""

from __future__ import annotations

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db  # noqa: E402
from app.config import MOCK_USER_ID  # noqa: E402

AUDIO = b"RIFF-not-really-audio-but-bytes"


@pytest.fixture()
def path(tmp_path: Path) -> Path:
    p = tmp_path / "t.db"
    db.init_db(p)
    return p


def _upload(path: Path, audio: bytes = AUDIO) -> int:
    return db.replace_clip(
        path, source="upload", mime_type="audio/wav", original_filename="a.wav",
        duration_seconds=1.0, audio=audio,
    ).id


def _published(path: Path) -> int:
    return db.create_clip(
        path, user_id=MOCK_USER_ID, title="t", description=None, transcript="creator text",
        mime_type="audio/wav", original_filename="a.wav", duration_seconds=1.0, audio=AUDIO,
    ).id


def _count(path: Path) -> int:
    with closing(db.connect(path)) as conn:
        return int(conn.execute("SELECT COUNT(*) FROM transcriptions").fetchone()[0])


def test_ac11_enqueue_is_idempotent_and_requires_existing_clip(path: Path) -> None:
    clip = _upload(path)
    assert db.enqueue_transcription(path, clip_id=clip) is True
    assert db.enqueue_transcription(path, clip_id=clip) is False
    assert db.enqueue_transcription(path, clip_id=999) is False
    record = db.get_transcription(path, clip_id=clip)
    assert record is not None and record.status == "pending" and record.attempts == 0


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at) "
        "VALUES (?, ?, 'weird', 'x', 'x')",
        # completed requires text and completed_at
        "INSERT INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at) "
        "VALUES (?, ?, 'completed', 'x', 'x')",
        # failed requires an error code
        "INSERT INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at) "
        "VALUES (?, ?, 'failed', 'x', 'x')",
        # processing requires a claim token
        "INSERT INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at) "
        "VALUES (?, ?, 'processing', 'x', 'x')",
    ],
)
def test_ac11_check_constraints_reject_inconsistent_rows(path: Path, sql: str) -> None:
    clip = _upload(path)
    with closing(db.connect(path)) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql, (clip, "a" * 64))


def test_ac11_no_speech_rows_must_have_empty_text_and_no_language(path: Path) -> None:
    clip = _upload(path)
    with closing(db.connect(path)) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO transcriptions (clip_id, audio_sha256, status, text, no_speech, language, "
            "created_at, updated_at, completed_at) VALUES (?, ?, 'completed', '', 1, 'en', 'x', 'x', 'x')",
            (clip, "a" * 64),
        )


def test_ac11_unknown_error_code_rejected_by_schema(path: Path) -> None:
    clip = _upload(path)
    with closing(db.connect(path)) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO transcriptions (clip_id, audio_sha256, status, error_code, created_at, updated_at) "
            "VALUES (?, ?, 'failed', 'BOGUS', 'x', 'x')",
            (clip, "a" * 64),
        )


def test_ac11_one_row_per_clip(path: Path) -> None:
    clip = _upload(path)
    db.enqueue_transcription(path, clip_id=clip)
    with closing(db.connect(path)) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at) "
            "VALUES (?, ?, 'pending', 'x', 'x')",
            (clip, "a" * 64),
        )


def test_ac11_cascade_on_replace_delete_and_reset(path: Path) -> None:
    first = _upload(path)
    db.enqueue_transcription(path, clip_id=first)
    second = _upload(path, b"other bytes")  # replace_clip deletes the old slot row
    assert db.get_transcription(path, clip_id=first) is None
    db.enqueue_transcription(path, clip_id=second)
    db.delete_current_clip(path, source="upload")
    assert _count(path) == 0

    pub = _published(path)
    db.enqueue_transcription(path, clip_id=pub)
    db.delete_clip(path, clip_id=pub, user_id=MOCK_USER_ID)
    assert _count(path) == 0

    db.enqueue_transcription(path, clip_id=_published(path))
    db.reset_db(path)
    assert _count(path) == 0


def test_ac11_claim_and_fenced_writes(path: Path) -> None:
    clip = _upload(path)
    db.enqueue_transcription(path, clip_id=clip)
    job = db.claim_next_transcription(path)
    assert job is not None and job.clip_id == clip and job.attempts == 1
    assert db.claim_next_transcription(path) is None  # nothing else pending

    stale = db.TranscriptionJob(job.id, job.clip_id, job.audio_sha256, "not-the-token", job.attempts)
    assert db.complete_transcription(
        path, stale, text="x", no_speech=False, language="en", language_probability=0.9, model="base"
    ) is False
    assert db.complete_transcription(
        path, job, text="hello", no_speech=False, language="en", language_probability=0.9, model="base"
    ) is True
    # A second write with the same (now released) claim is discarded.
    assert db.fail_transcription(path, job, error_code="TIMEOUT") is False
    record = db.get_transcription(path, clip_id=clip)
    assert record is not None and record.status == "completed" and record.text == "hello"


def test_ac11_no_speech_write_clears_text_and_language(path: Path) -> None:
    clip = _upload(path)
    db.enqueue_transcription(path, clip_id=clip)
    job = db.claim_next_transcription(path)
    assert job is not None
    assert db.complete_transcription(
        path, job, text="ignored", no_speech=True, language="en", language_probability=0.5, model="base"
    )
    record = db.get_transcription(path, clip_id=clip)
    assert record is not None
    assert (record.text, record.no_speech, record.language, record.language_probability) == ("", True, None, None)


def test_ac11_write_discarded_when_clip_replaced_or_audio_changed(path: Path) -> None:
    clip = _upload(path)
    db.enqueue_transcription(path, clip_id=clip)
    job = db.claim_next_transcription(path)
    assert job is not None
    _upload(path, b"replacement")  # cascade removes the claimed row
    assert db.complete_transcription(
        path, job, text="late", no_speech=False, language="en", language_probability=1.0, model="base"
    ) is False

    clip2 = db.get_current_clip(path, source="upload")
    assert clip2 is not None
    db.enqueue_transcription(path, clip_id=clip2.id)
    job2 = db.claim_next_transcription(path)
    assert job2 is not None
    with closing(db.connect(path)) as conn:  # audio digest changed underneath the job
        conn.execute("UPDATE clips SET sha256 = ? WHERE id = ?", ("f" * 64, clip2.id))
    assert db.fail_transcription(path, job2, error_code="TIMEOUT") is False


def test_ac11_recovery_requeues_or_interrupts(path: Path) -> None:
    a, b = _upload(path), _published(path)
    for clip in (a, b):
        db.enqueue_transcription(path, clip_id=clip)
    job_a = db.claim_next_transcription(path)
    job_b = db.claim_next_transcription(path)
    assert job_a is not None and job_b is not None
    with closing(db.connect(path)) as conn:
        conn.execute("UPDATE transcriptions SET attempts = 3 WHERE clip_id = ?", (b,))
    assert db.recover_transcriptions(path, max_attempts=3) == (1, 1)
    ra, rb = db.get_transcription(path, clip_id=a), db.get_transcription(path, clip_id=b)
    assert ra is not None and ra.status == "pending"
    assert rb is not None and rb.status == "failed" and rb.error_code == "INTERRUPTED"
    # the old claim on `a` can no longer write
    assert db.complete_transcription(
        path, job_a, text="old", no_speech=False, language="en", language_probability=1.0, model="base"
    ) is False


def test_ac11_backfill_and_sweep(path: Path) -> None:
    a, b = _upload(path), _published(path)
    assert db.backfill_transcriptions(path) == 2
    assert db.backfill_transcriptions(path) == 0
    with closing(db.connect(path)) as conn:
        conn.execute("UPDATE transcriptions SET audio_sha256 = ? WHERE clip_id = ?", ("0" * 64, a))
    assert db.sweep_stale_transcriptions(path) == 1
    assert db.get_transcription(path, clip_id=a) is None
    assert db.get_transcription(path, clip_id=b) is not None
    assert db.backfill_transcriptions(path) == 1


def test_ac11_request_transcription_rules(path: Path) -> None:
    clip = _upload(path)
    record, conflict = db.request_transcription(path, clip_id=clip)  # no row yet → created
    assert conflict is None and record is not None and record.status == "pending"
    assert db.request_transcription(path, clip_id=clip) == (None, "pending")
    job = db.claim_next_transcription(path)
    assert job is not None
    db.fail_transcription(path, job, error_code="ENGINE_UNAVAILABLE")
    record, conflict = db.request_transcription(path, clip_id=clip)
    assert conflict is None and record is not None
    assert (record.status, record.attempts, record.error_code) == ("pending", 0, None)


def test_ac11_migration_adds_table_to_pre_s11_database_without_touching_clips(tmp_path: Path) -> None:
    p = tmp_path / "old.db"
    db.init_db(p)
    clip = _upload(p)
    with closing(db.connect(p)) as conn:
        conn.execute("DROP TABLE transcriptions;")  # simulate a database created before S-11
        before = conn.execute("SELECT id, sha256, audio FROM clips").fetchall()
    db.init_db(p)
    with closing(db.connect(p)) as conn:
        assert conn.execute("SELECT id, sha256, audio FROM clips").fetchall() == before
        assert conn.execute("SELECT COUNT(*) FROM transcriptions").fetchone()[0] == 0
    assert db.enqueue_transcription(p, clip_id=clip) is True


def test_ac11_visibility_matches_audio_rule(path: Path) -> None:
    other = db.create_user(path, username="viewer", display_name=None).id
    slot = _upload(path)
    pub = _published(path)
    assert db.get_visible_clip_owner(path, clip_id=slot, viewer_id=MOCK_USER_ID) == MOCK_USER_ID
    assert db.get_visible_clip_owner(path, clip_id=slot, viewer_id=other) is None
    assert db.get_visible_clip_owner(path, clip_id=pub, viewer_id=other) == MOCK_USER_ID
