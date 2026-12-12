"""SQLite STRICT schema, constraint, seed, and repository tests (INV-01..03, 07..11, 13, 16..18)."""

from __future__ import annotations

import hashlib
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import MAX_RECORDING_BYTES, MAX_UPLOAD_BYTES, MOCK_USER_ID  # noqa: E402
from app.db import (  # noqa: E402
    MAX_INT64,
    connect,
    delete_current_clip,
    ensure_sqlite_version,
    get_clip_audio,
    get_current_clip,
    get_user,
    init_db,
    parse_clip_id,
    replace_clip,
    reset_db,
)
from app.errors import ApiError  # noqa: E402


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _insert_raw_clip(
    conn: sqlite3.Connection,
    *,
    owner_id: str = MOCK_USER_ID,
    source: str = "upload",
    status: str = "unpublished",
    mime_type: str = "audio/wav",
    original_filename: str | None = "tone.wav",
    duration_seconds: float = 5.0,
    byte_size: int | None = None,
    sha256: str | None = None,
    audio: object = b"RIFFDATA",
    created_at: str = "2026-12-06T00:00:00Z",
) -> None:
    raw_bytes = audio if isinstance(audio, (bytes, bytearray)) else b"RIFFDATA"
    conn.execute(
        """
        INSERT INTO clips (
            owner_id, source, status, mime_type, original_filename,
            duration_seconds, byte_size, sha256, audio, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            owner_id,
            source,
            status,
            mime_type,
            original_filename,
            duration_seconds,
            byte_size if byte_size is not None else len(raw_bytes),
            sha256 if sha256 is not None else _sha256(raw_bytes),
            audio,
            created_at,
        ),
    )


@pytest.fixture()
def initialized_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "constraints.db"
    init_db(db_path)
    return db_path


def test_sqlite_version_and_pragmas(
    initialized_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Startup refuses SQLite < 3.37.0, and connections enforce FK + WAL + busy_timeout."""
    with closing(connect(initialized_db)) as conn:
        assert conn.execute("PRAGMA foreign_keys;").fetchone()[0] == 1
        assert conn.execute("PRAGMA journal_mode;").fetchone()[0].lower() == "wal"
        assert conn.execute("PRAGMA busy_timeout;").fetchone()[0] == 5000

    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 36, 0))
    with pytest.raises(RuntimeError, match="3.37.0"):
        ensure_sqlite_version()


def test_inv16_seed_idempotent_and_user_checks(initialized_db: Path) -> None:
    """INV-16: init_db idempotently seeds the demo user and rejects blank user fields."""
    init_db(initialized_db)
    init_db(initialized_db)

    with closing(connect(initialized_db)) as conn:
        rows = conn.execute("SELECT id, display_name FROM users").fetchall()
    assert [(r["id"], r["display_name"]) for r in rows] == [(MOCK_USER_ID, "Demo User")]

    user = get_user(initialized_db)
    assert user is not None
    assert (user.id, user.display_name) == (MOCK_USER_ID, "Demo User")

    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO users (username, display_name, created_at) VALUES ('u2', '   ', '2026-12-10T00:00:00Z')"
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO users (username, display_name, created_at) VALUES ('   ', 'Name', '2026-12-10T00:00:00Z')"
            )


def test_inv01_fk_enforced(initialized_db: Path) -> None:
    """INV-01: clips.owner_id must reference an existing user and cascades on delete."""
    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, owner_id="01a26702-0000-7000-8000-000000000000")

    replace_clip(
        initialized_db,
        source="upload",
        mime_type="audio/wav",
        original_filename="tone.wav",
        duration_seconds=5.0,
        audio=b"WAVBYTES",
    )
    with closing(connect(initialized_db)) as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (MOCK_USER_ID,))
        count = conn.execute("SELECT COUNT(*) FROM clips").fetchone()[0]
    assert count == 0


def test_inv02_unique_upload_slot_and_atomic_replace(initialized_db: Path) -> None:
    """INV-02, INV-11: UNIQUE(owner_id, source) blocks duplicate uploads; replace_clip increases id."""
    first = replace_clip(
        initialized_db,
        source="upload",
        mime_type="audio/wav",
        original_filename="first.wav",
        duration_seconds=5.0,
        audio=b"FIRST",
    )
    assert first.id >= 1
    assert first.clip_id == f"clip-{first.id}"

    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, source="upload", original_filename="dup.wav")

    second = replace_clip(
        initialized_db,
        source="upload",
        mime_type="audio/mpeg",
        original_filename="second.mp3",
        duration_seconds=12.5,
        audio=b"SECOND",
    )
    assert second.id > first.id
    current = get_current_clip(initialized_db, source="upload")
    assert current == second


def test_inv03_recording_and_upload_coexist(initialized_db: Path) -> None:
    """INV-03: One upload and one recording coexist; duplicate recording fails UNIQUE."""
    upload = replace_clip(
        initialized_db,
        source="upload",
        mime_type="audio/wav",
        original_filename="tone.wav",
        duration_seconds=5.0,
        audio=b"UPLOAD",
    )
    rec = replace_clip(
        initialized_db,
        source="recording",
        mime_type="audio/webm",
        original_filename=None,
        duration_seconds=75.0,
        audio=b"RECORDING",
    )
    assert get_current_clip(initialized_db, source="upload") == upload
    assert get_current_clip(initialized_db, source="recording") == rec

    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(
                conn,
                source="recording",
                mime_type="audio/webm",
                original_filename=None,
            )

    assert delete_current_clip(initialized_db, source="upload") is True
    assert delete_current_clip(initialized_db, source="upload") is False
    assert get_current_clip(initialized_db, source="upload") is None
    assert get_current_clip(initialized_db, source="recording") == rec


def test_inv07_blob_type_and_size_checks(initialized_db: Path) -> None:
    """INV-06, INV-07: audio must be non-empty BLOB matching byte_size and source size limits."""
    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, audio=b"", byte_size=0)
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, audio=b"ABCD", byte_size=5)
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, audio="not-a-blob", byte_size=8)
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, audio=12345, byte_size=8)
        with pytest.raises(sqlite3.IntegrityError):
            # Exceeds upload 20 MiB CHECK without allocating 20 MiB BLOB (byte_size mismatch also guarded)
            conn.execute(
                """
                INSERT INTO clips (
                    owner_id, source, status, mime_type, original_filename,
                    duration_seconds, byte_size, sha256, audio, created_at
                ) VALUES (?, 'upload', 'unpublished', 'audio/wav', 'big.wav', 5.0, ?, ?, zeroblob(?), '2026-12-06T00:00:00Z')
                """,
                (MOCK_USER_ID, MAX_UPLOAD_BYTES + 1, "0" * 64, MAX_UPLOAD_BYTES + 1),
            )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO clips (
                    owner_id, source, status, mime_type, original_filename,
                    duration_seconds, byte_size, sha256, audio, created_at
                ) VALUES (?, 'recording', 'unpublished', 'audio/webm', NULL, 5.0, ?, ?, zeroblob(?), '2026-12-06T00:00:00Z')
                """,
                (MOCK_USER_ID, MAX_RECORDING_BYTES + 1, "0" * 64, MAX_RECORDING_BYTES + 1),
            )


def test_inv09_status_check(initialized_db: Path) -> None:
    """INV-09: Only status='unpublished' is allowed."""
    with closing(connect(initialized_db)) as conn:
        for bad_status in ("published", "draft", ""):
            with pytest.raises(sqlite3.IntegrityError):
                _insert_raw_clip(conn, status=bad_status)


def test_inv13_filename_by_source(initialized_db: Path) -> None:
    """INV-13: original_filename must be nonblank for uploads and NULL for recordings."""
    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, source="upload", original_filename=None)
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, source="upload", original_filename="   ")
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(
                conn,
                source="recording",
                mime_type="audio/webm",
                original_filename="rec.webm",
            )


def test_inv17_source_sha256_duration_and_strict_types(initialized_db: Path) -> None:
    """INV-17: Invalid source, sha256 hex format, duration bounds, and STRICT types fail."""
    with closing(connect(initialized_db)) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, source="livestream")

        for bad_sha in ("a" * 63, "a" * 65, "A" * 64, ("g" + "0" * 63)):
            with pytest.raises(sqlite3.IntegrityError):
                _insert_raw_clip(conn, sha256=bad_sha)

        for bad_dur in (-0.1, 0.0, 60.01, float("inf"), float("nan")):
            with pytest.raises(sqlite3.IntegrityError):
                _insert_raw_clip(conn, duration_seconds=bad_dur)

        # Recordings allow 0.0 and >60 s, but reject negative, Inf, and NaN
        for bad_rec_dur in (-1.0, float("inf"), float("nan")):
            with pytest.raises(sqlite3.IntegrityError):
                _insert_raw_clip(
                    conn,
                    source="recording",
                    mime_type="audio/webm",
                    original_filename=None,
                    duration_seconds=bad_rec_dur,
                )

        # STRICT rejects non-coercible wrong column types (e.g., non-numeric TEXT in INTEGER, BLOB in TEXT)
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, byte_size="eight")  # type: ignore[arg-type]
        with pytest.raises(sqlite3.IntegrityError):
            _insert_raw_clip(conn, mime_type=b"audio/wav")  # type: ignore[arg-type]


def test_inv18_mime_checks_by_source(initialized_db: Path) -> None:
    """INV-04, INV-18: Source-specific MIME CHECKs reject non-permitted values."""
    with closing(connect(initialized_db)) as conn:
        for bad_upload_mime in ("audio/webm", "audio/ogg", "audio/x-wav", "text/plain"):
            with pytest.raises(sqlite3.IntegrityError):
                _insert_raw_clip(conn, source="upload", mime_type=bad_upload_mime)

        for bad_rec_mime in ("audio/flac", "video/webm", "audio/x-wav"):
            with pytest.raises(sqlite3.IntegrityError):
                _insert_raw_clip(
                    conn,
                    source="recording",
                    mime_type=bad_rec_mime,
                    original_filename=None,
                )


def test_inv08_sha256_readback_and_rollback_preserves_existing(
    initialized_db: Path,
) -> None:
    """INV-08, INV-10: Hash mismatch on write rolls back; tampered hash on read raises STORAGE_FAILED."""
    kept = replace_clip(
        initialized_db,
        source="upload",
        mime_type="audio/wav",
        original_filename="kept.wav",
        duration_seconds=5.0,
        audio=b"KEPT_BYTES",
    )

    with pytest.raises(ApiError) as exc_info:
        replace_clip(
            initialized_db,
            source="upload",
            mime_type="audio/wav",
            original_filename="bad.wav",
            duration_seconds=5.0,
            audio=b"NEW_BYTES",
            expected_sha256="0" * 64,
        )
    assert exc_info.value.code == "STORAGE_FAILED"
    assert get_current_clip(initialized_db, source="upload") == kept

    # Corrupt stored sha256 directly and ensure read-back raises 500 STORAGE_FAILED
    with closing(connect(initialized_db)) as conn:
        conn.execute(
            "UPDATE clips SET sha256 = ? WHERE id = ?",
            ("f" * 64, kept.id),
        )
    with pytest.raises(ApiError) as read_exc:
        get_clip_audio(initialized_db, clip_id=kept.id)
    assert read_exc.value.code == "STORAGE_FAILED"

    reset_db(initialized_db)
    assert get_current_clip(initialized_db, source="upload") is None


def test_inv08_in_transaction_readback_mismatch_rolls_back(
    initialized_db: Path,
) -> None:
    """INV-08, INV-10: Trigger-induced post-insert sha256 corruption triggers pre-commit rollback."""
    kept = replace_clip(
        initialized_db,
        source="upload",
        mime_type="audio/wav",
        original_filename="kept.wav",
        duration_seconds=5.0,
        audio=b"ORIGINAL_AUDIO_BYTES",
    )

    with closing(connect(initialized_db)) as conn:
        conn.execute(
            f"""
            CREATE TRIGGER test_corrupt_sha256_after_insert
            AFTER INSERT ON clips
            BEGIN
                UPDATE clips SET sha256 = '{"f" * 64}' WHERE id = NEW.id;
            END;
            """
        )

    try:
        new_bytes = b"REPLACEMENT_AUDIO_BYTES"
        with pytest.raises(ApiError) as write_exc:
            replace_clip(
                initialized_db,
                source="upload",
                mime_type="audio/wav",
                original_filename="new.wav",
                duration_seconds=5.0,
                audio=new_bytes,
                expected_sha256=_sha256(new_bytes),
            )
        assert write_exc.value.code == "STORAGE_FAILED"
        assert write_exc.value.status_code == 500
    finally:
        with closing(connect(initialized_db)) as conn:
            conn.execute("DROP TRIGGER IF EXISTS test_corrupt_sha256_after_insert;")

    assert get_current_clip(initialized_db, source="upload") == kept
    stored = get_clip_audio(initialized_db, clip_id=kept.id)
    assert stored is not None
    assert stored.audio == b"ORIGINAL_AUDIO_BYTES"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("clip-1", 1),
        ("clip-42", 42),
        (f"clip-{MAX_INT64}", MAX_INT64),
        ("clip-0", None),
        ("clip-01", None),
        ("clip--1", None),
        ("abc", None),
        ("123", None),
        ("", None),
        ("clip-", None),
        ("clip-1\n", None),
        (f"clip-{MAX_INT64 + 1}", None),
        ("clip-99999999999999999999", None),
    ],
)
def test_parse_clip_id_edges(raw: str, expected: int | None) -> None:
    """E8 parse_clip_id accepts ^clip-[1-9][0-9]{0,18}$ within signed 64-bit only."""
    assert parse_clip_id(raw) == expected


def test_social_tables_constraints_and_cascades(initialized_db: Path) -> None:
    """follows, comments, likes, and multi-clip rows enforce CHECKs, UNIQUEs, and ON DELETE CASCADE."""
    from app.db import (
        create_clip,
        create_comment,
        create_follow,
        create_user,
        ensure_like,
        get_user_by_username,
        list_clips,
    )

    alice = create_user(initialized_db, username="alice")
    bob = create_user(initialized_db, username="bob")
    assert alice.id != bob.id
    assert alice.id != MOCK_USER_ID
    assert get_user_by_username(initialized_db, "alice") == alice

    # Multiple published clips per user are allowed while upload slot remains unique
    c1 = create_clip(
        initialized_db,
        user_id=alice.id,
        title="Clip 1",
        description="desc",
        transcript="txt",
        mime_type="audio/wav",
        original_filename="one.wav",
        duration_seconds=5.0,
        audio=b"WAV1",
    )
    c2 = create_clip(
        initialized_db,
        user_id=alice.id,
        title="Clip 2",
        description=None,
        transcript=None,
        mime_type="audio/mpeg",
        original_filename="two.mp3",
        duration_seconds=10.0,
        audio=b"MP32",
    )
    assert c2.id > c1.id
    all_clips, total = list_clips(initialized_db, page=1, page_size=10)
    assert total == 2
    assert len(all_clips) == 2

    with closing(connect(initialized_db)) as conn:
        # source='clip' requires non-blank title
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO clips (
                    owner_id, source, status, title, mime_type, original_filename,
                    duration_seconds, byte_size, sha256, audio, created_at
                ) VALUES (?, 'clip', 'published', '   ', 'audio/wav', 'a.wav', 5.0, 4, ?, ?, '2026-12-10T00:00:00Z')
                """,
                (alice.id, _sha256(b"ABCD"), b"ABCD"),
            )
        # Self-follow blocked at DB level
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO follows (follower_id, followed_id, created_at) VALUES (?, ?, '2026-12-10T00:00:00Z')",
                (alice.id, alice.id),
            )
        # Blank comment text blocked at DB level
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO comments (user_id, clip_id, text, created_at) VALUES (?, ?, '   ', '2026-12-10T00:00:00Z')",
                (bob.id, c1.id),
            )

    follow = create_follow(initialized_db, follower_id=bob.id, followed_id=alice.id)
    assert follow.id >= 1
    create_comment(initialized_db, user_id=bob.id, clip_id=c1.id, text="Nice!")
    ensure_like(initialized_db, user_id=bob.id, clip_id=c1.id)

    # Deleting user cascades clips, follows, comments, likes
    with closing(connect(initialized_db)) as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (alice.id,))
        assert conn.execute("SELECT COUNT(*) FROM clips WHERE owner_id = ?", (alice.id,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM follows").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM likes").fetchone()[0] == 0


def test_legacy_v1_schema_migrates_safely(tmp_path: Path) -> None:
    """init_db upgrades a pre-revamp v1 database in-place preserving existing rows."""
    db_path = tmp_path / "legacy_v1.db"
    with closing(connect(db_path)) as conn:
        conn.executescript(
            """
            CREATE TABLE users (
              id           TEXT NOT NULL PRIMARY KEY CHECK (length(trim(id)) > 0),
              display_name TEXT NOT NULL CHECK (length(trim(display_name)) > 0)
            ) STRICT;
            INSERT INTO users (id, display_name) VALUES ('user-1', 'Demo User');
            CREATE TABLE clips (
              id                INTEGER PRIMARY KEY AUTOINCREMENT,
              owner_id          TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
              source            TEXT    NOT NULL CHECK (source IN ('recording', 'upload')),
              status            TEXT    NOT NULL DEFAULT 'unpublished' CHECK (status = 'unpublished'),
              mime_type         TEXT    NOT NULL CHECK (length(trim(mime_type)) > 0),
              original_filename TEXT        NULL,
              duration_seconds  REAL    NOT NULL,
              byte_size         INTEGER NOT NULL,
              sha256            TEXT    NOT NULL,
              audio             BLOB    NOT NULL,
              created_at        TEXT    NOT NULL,
              UNIQUE (owner_id, source)
            ) STRICT;
            """
        )
        conn.execute(
            """
            INSERT INTO clips (
                owner_id, source, status, mime_type, original_filename,
                duration_seconds, byte_size, sha256, audio, created_at
            ) VALUES ('user-1', 'upload', 'unpublished', 'audio/wav', 'tone.wav', 5.0, ?, ?, ?, '2026-12-06T00:00:00Z')
            """,
            (6, _sha256(b"LEGACY"), b"LEGACY"),
        )

    init_db(db_path)

    user = get_user(db_path, MOCK_USER_ID)
    assert user is not None
    assert user.id == MOCK_USER_ID
    assert user.username == "demo_user"
    migrated_clip = get_current_clip(db_path, source="upload")
    assert migrated_clip is not None
    assert migrated_clip.owner_id == MOCK_USER_ID
    assert migrated_clip.original_filename == "tone.wav"

