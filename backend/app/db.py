"""SQLite STRICT schema, connection management, and atomic clip repository."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Literal

from app.config import MOCK_USER_DISPLAY_NAME, MOCK_USER_ID
from app.errors import ApiError

MIN_SQLITE_VERSION = (3, 37, 0)
BUSY_TIMEOUT_MS = 5000
MAX_INT64 = (1 << 63) - 1

_CLIP_ID_RE = re.compile(r"clip-([1-9][0-9]{0,18})")

ClipSource = Literal["recording", "upload"]

_SCHEMA_SQL = """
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
"""


@dataclass(frozen=True)
class UserRecord:
    """Row from the `users` table."""

    id: str
    display_name: str


@dataclass(frozen=True)
class ClipRecord:
    """Metadata row from the `clips` table."""

    id: int
    clip_id: str
    owner_id: str
    source: ClipSource
    status: Literal["unpublished"]
    mime_type: str
    original_filename: str | None
    duration_seconds: float
    byte_size: int
    sha256: str
    created_at: str


@dataclass(frozen=True)
class ClipAudio:
    """Verified audio bytes and metadata retrieved from `clips`."""

    id: int
    clip_id: str
    owner_id: str
    mime_type: str
    byte_size: int
    sha256: str
    audio: bytes


def ensure_sqlite_version() -> None:
    """Refuse to start if the runtime SQLite library predates STRICT tables (3.37.0)."""
    if sqlite3.sqlite_version_info < MIN_SQLITE_VERSION:
        raise RuntimeError(
            f"SQLite >= 3.37.0 required for STRICT tables, found {sqlite3.sqlite_version}"
        )


def format_clip_id(numeric_id: int) -> str:
    """Format an integer clip primary key as its external `clip-<id>` string."""
    return f"clip-{numeric_id}"


def parse_clip_id(raw: str) -> int | None:
    """Parse `clip-<n>` strictly within signed 64-bit positive integers, or return None."""
    if not isinstance(raw, str):
        return None
    match = _CLIP_ID_RE.fullmatch(raw)
    if match is None:
        return None
    numeric_id = int(match.group(1))
    if numeric_id < 1 or numeric_id > MAX_INT64:
        return None
    return numeric_id


def connect(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite connection configured with WAL, foreign keys, and busy timeout."""
    ensure_sqlite_version()
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS};")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
    except Exception:
        conn.close()
        raise
    return conn


@contextmanager
def _open_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(connect(db_path)) as conn:
        yield conn


def _rollback_quietly(conn: sqlite3.Connection) -> None:
    if conn.in_transaction:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass


def init_db(db_path: Path) -> None:
    """Create parent directory, apply STRICT schema, and idempotently seed user-1."""
    ensure_sqlite_version()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _open_connection(db_path) as conn:
        conn.executescript(_SCHEMA_SQL)


def check_health(db_path: Path) -> None:
    """Verify database connectivity and schema availability."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE id = ?",
            (MOCK_USER_ID,),
        ).fetchone()
        if row is None:
            raise sqlite3.OperationalError("Seed user missing from users table")


def get_user(db_path: Path, user_id: str = MOCK_USER_ID) -> UserRecord | None:
    """Fetch a user record by id."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, display_name FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return None
        return UserRecord(id=str(row["id"]), display_name=str(row["display_name"]))


def _row_to_clip_record(row: sqlite3.Row) -> ClipRecord:
    numeric_id = int(row["id"])
    return ClipRecord(
        id=numeric_id,
        clip_id=format_clip_id(numeric_id),
        owner_id=str(row["owner_id"]),
        source=row["source"],
        status=row["status"],
        mime_type=str(row["mime_type"]),
        original_filename=(
            str(row["original_filename"])
            if row["original_filename"] is not None
            else None
        ),
        duration_seconds=float(row["duration_seconds"]),
        byte_size=int(row["byte_size"]),
        sha256=str(row["sha256"]),
        created_at=str(row["created_at"]),
    )


def replace_clip(
    db_path: Path,
    *,
    owner_id: str = MOCK_USER_ID,
    source: ClipSource,
    mime_type: str,
    original_filename: str | None,
    duration_seconds: float,
    audio: bytes,
    expected_sha256: str | None = None,
) -> ClipRecord:
    """Atomically replace the single clip slot for (owner_id, source) and verify SHA-256."""
    digest = hashlib.sha256(audio).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ApiError("STORAGE_FAILED", 500)

    byte_size = len(audio)
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            conn.execute(
                "DELETE FROM clips WHERE owner_id = ? AND source = ?",
                (owner_id, source),
            )
            cursor = conn.execute(
                """
                INSERT INTO clips (
                    owner_id,
                    source,
                    status,
                    mime_type,
                    original_filename,
                    duration_seconds,
                    byte_size,
                    sha256,
                    audio,
                    created_at
                ) VALUES (?, ?, 'unpublished', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    owner_id,
                    source,
                    mime_type,
                    original_filename,
                    duration_seconds,
                    byte_size,
                    digest,
                    sqlite3.Binary(audio),
                    created_at,
                ),
            )
            new_id = cursor.lastrowid
            if new_id is None:
                raise ApiError("STORAGE_FAILED", 500)

            row = conn.execute(
                """
                SELECT id, owner_id, source, status, mime_type, original_filename,
                       duration_seconds, byte_size, sha256, audio, created_at
                FROM clips
                WHERE id = ?
                """,
                (new_id,),
            ).fetchone()
            if row is None:
                raise ApiError("STORAGE_FAILED", 500)

            stored_bytes = bytes(row["audio"])
            stored_digest = hashlib.sha256(stored_bytes).hexdigest()
            if (
                len(stored_bytes) != byte_size
                or str(row["sha256"]) != digest
                or stored_digest != digest
            ):
                raise ApiError("STORAGE_FAILED", 500)

            conn.execute("COMMIT;")
            return _row_to_clip_record(row)
        except Exception:
            _rollback_quietly(conn)
            raise


def get_current_clip(
    db_path: Path,
    *,
    owner_id: str = MOCK_USER_ID,
    source: ClipSource,
) -> ClipRecord | None:
    """Fetch the current clip metadata for (owner_id, source), or None."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, owner_id, source, status, mime_type, original_filename,
                   duration_seconds, byte_size, sha256, created_at
            FROM clips
            WHERE owner_id = ? AND source = ?
            """,
            (owner_id, source),
        ).fetchone()
        if row is None:
            return None
        return _row_to_clip_record(row)


def delete_current_clip(
    db_path: Path,
    *,
    owner_id: str = MOCK_USER_ID,
    source: ClipSource,
) -> bool:
    """Idempotently delete the current clip for (owner_id, source) in one transaction."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            cursor = conn.execute(
                "DELETE FROM clips WHERE owner_id = ? AND source = ?",
                (owner_id, source),
            )
            conn.execute("COMMIT;")
            return cursor.rowcount > 0
        except Exception:
            _rollback_quietly(conn)
            raise


def get_clip_audio(
    db_path: Path,
    *,
    clip_id: int,
    owner_id: str = MOCK_USER_ID,
) -> ClipAudio | None:
    """Fetch audio bytes for an owned clip, verifying stored SHA-256 before returning."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, owner_id, mime_type, byte_size, sha256, audio
            FROM clips
            WHERE id = ? AND owner_id = ?
            """,
            (clip_id, owner_id),
        ).fetchone()
        if row is None:
            return None

        stored_bytes = bytes(row["audio"])
        expected_sha256 = str(row["sha256"])
        expected_size = int(row["byte_size"])
        actual_sha256 = hashlib.sha256(stored_bytes).hexdigest()
        if actual_sha256 != expected_sha256 or len(stored_bytes) != expected_size:
            raise ApiError("STORAGE_FAILED", 500)

        numeric_id = int(row["id"])
        return ClipAudio(
            id=numeric_id,
            clip_id=format_clip_id(numeric_id),
            owner_id=str(row["owner_id"]),
            mime_type=str(row["mime_type"]),
            byte_size=expected_size,
            sha256=expected_sha256,
            audio=stored_bytes,
        )


def reset_db(db_path: Path) -> None:
    """Clear all clips and ensure the default mock user seed exists (test mode only)."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            conn.execute("DELETE FROM clips;")
            conn.execute(
                "INSERT OR IGNORE INTO users (id, display_name) VALUES (?, ?)",
                (MOCK_USER_ID, MOCK_USER_DISPLAY_NAME),
            )
            conn.execute("COMMIT;")
        except Exception:
            _rollback_quietly(conn)
            raise
