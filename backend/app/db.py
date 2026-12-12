"""SQLite STRICT schema, connection management, and repository operations."""

from __future__ import annotations

import hashlib
import re
import sqlite3
import threading
import uuid
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Literal

from app.config import (
    MOCK_USER_CREATED_AT,
    MOCK_USER_DISPLAY_NAME,
    MOCK_USER_ID,
    MOCK_USER_USERNAME,
    get_ephemeral_user_id,
)
from app.errors import ApiError

MIN_SQLITE_VERSION = (3, 37, 0)
BUSY_TIMEOUT_MS = 5000
MAX_INT64 = (1 << 63) - 1

_CLIP_ID_RE = re.compile(r"clip-([1-9][0-9]{0,18})")

ClipSource = Literal["recording", "upload", "clip"]
ClipStatus = Literal["unpublished", "published"]

_USERS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS users (
  id            TEXT PRIMARY KEY,
  username      TEXT NOT NULL UNIQUE CHECK (length(trim(username)) > 0),
  display_name  TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
  created_at    TEXT NOT NULL,
  last_login_at TEXT NULL
) STRICT;
"""

_CLIPS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS clips (
  id                INTEGER PRIMARY KEY AUTOINCREMENT,
  owner_id          TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  source            TEXT    NOT NULL CHECK (source IN ('recording', 'upload', 'clip')),
  status            TEXT    NOT NULL DEFAULT 'unpublished' CHECK (status IN ('unpublished', 'published')),
  title             TEXT        NULL,
  description       TEXT        NULL,
  transcript        TEXT        NULL,
  mime_type         TEXT    NOT NULL CHECK (length(trim(mime_type)) > 0),
  original_filename TEXT        NULL,
  duration_seconds  REAL    NOT NULL CHECK (duration_seconds >= 0
                                        AND duration_seconds <= 1.7976931348623157e308),
  byte_size         INTEGER NOT NULL CHECK (byte_size > 0),
  sha256            TEXT    NOT NULL CHECK (length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
  audio             BLOB    NOT NULL CHECK (typeof(audio) = 'blob' AND length(audio) = byte_size),
  created_at        TEXT    NOT NULL,

  CHECK ((source = 'recording' AND original_filename IS NULL)
      OR (source IN ('upload', 'clip') AND original_filename IS NOT NULL
                                       AND length(trim(original_filename)) > 0)),
  CHECK (source IN ('recording', 'clip') OR status = 'unpublished'),
  CHECK (source <> 'recording' OR status = 'unpublished'),
  CHECK (source <> 'clip' OR (title IS NOT NULL AND length(trim(title)) > 0)),
  CHECK (source NOT IN ('upload', 'clip') OR mime_type IN ('audio/mpeg', 'audio/wav', 'audio/mp4')),
  CHECK (source <> 'recording' OR mime_type IN ('audio/webm', 'audio/ogg', 'audio/mp4', 'audio/wav', 'audio/mpeg')),
  CHECK (source NOT IN ('upload', 'clip') OR (duration_seconds > 0 AND duration_seconds <= 60)),
  CHECK (source NOT IN ('upload', 'clip') OR byte_size <= 20971520),
  CHECK (source <> 'recording' OR byte_size <= 52428800)
) STRICT;

CREATE UNIQUE INDEX IF NOT EXISTS idx_clips_current_slot
  ON clips(owner_id, source)
  WHERE source IN ('recording', 'upload');
"""

_FOLLOWS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS follows (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  follower_id TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  followed_id TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at  TEXT NOT NULL,
  UNIQUE (follower_id, followed_id),
  CHECK (follower_id <> followed_id)
) STRICT;
"""

_COMMENTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS comments (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  clip_id    INTEGER NOT NULL REFERENCES clips(id) ON DELETE CASCADE,
  text       TEXT    NOT NULL CHECK (length(trim(text)) > 0),
  created_at TEXT    NOT NULL
) STRICT;
"""

_LIKES_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS likes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    TEXT    NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  clip_id    INTEGER NOT NULL REFERENCES clips(id) ON DELETE CASCADE,
  created_at TEXT    NOT NULL,
  UNIQUE (user_id, clip_id)
) STRICT;
"""

# S-11 automatic transcriptions (docs/design/S-11.md §5.1). One row per clip, removed with its clip.
TRANSCRIPTION_ERROR_CODES = (
    "ENGINE_UNAVAILABLE",
    "AUDIO_INTEGRITY",
    "AUDIO_TOO_LONG",
    "AUDIO_DECODE_FAILED",
    "TIMEOUT",
    "INFERENCE_FAILED",
    "INTERRUPTED",
)

_TRANSCRIPTIONS_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS transcriptions (
  id                   INTEGER PRIMARY KEY AUTOINCREMENT,
  clip_id              INTEGER NOT NULL UNIQUE REFERENCES clips(id) ON DELETE CASCADE,
  audio_sha256         TEXT    NOT NULL CHECK (length(audio_sha256) = 64
                                               AND audio_sha256 NOT GLOB '*[^0-9a-f]*'),
  status               TEXT    NOT NULL CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
  claim_token          TEXT        NULL,
  text                 TEXT        NULL,
  no_speech            INTEGER NOT NULL DEFAULT 0 CHECK (no_speech IN (0, 1)),
  language             TEXT        NULL,
  language_probability REAL        NULL CHECK (language_probability IS NULL
                                               OR (language_probability >= 0 AND language_probability <= 1)),
  model                TEXT        NULL,
  error_code           TEXT        NULL CHECK (error_code IS NULL OR error_code IN (
                         {", ".join(f"'{c}'" for c in TRANSCRIPTION_ERROR_CODES)})),
  attempts             INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  created_at           TEXT    NOT NULL,
  updated_at           TEXT    NOT NULL,
  started_at           TEXT        NULL,
  completed_at         TEXT        NULL,

  CHECK ((status = 'processing') = (claim_token IS NOT NULL)),
  CHECK ((status = 'completed') = (text IS NOT NULL)),
  CHECK (status <> 'completed'
         OR (no_speech = 1 AND text = '' AND language IS NULL)
         OR (no_speech = 0 AND length(trim(text)) > 0)),
  CHECK ((status = 'failed') = (error_code IS NOT NULL)),
  CHECK ((status = 'completed') = (completed_at IS NOT NULL))
) STRICT;

CREATE INDEX IF NOT EXISTS idx_transcriptions_queue ON transcriptions(status, id);
"""

_SCHEMA_SQL = f"""
{_USERS_TABLE_SQL}

INSERT OR IGNORE INTO users (id, username, display_name, created_at, last_login_at)
VALUES ('{MOCK_USER_ID}', '{MOCK_USER_USERNAME}', '{MOCK_USER_DISPLAY_NAME}', '{MOCK_USER_CREATED_AT}', NULL);

{_CLIPS_TABLE_SQL}
{_FOLLOWS_TABLE_SQL}
{_COMMENTS_TABLE_SQL}
{_LIKES_TABLE_SQL}
{_TRANSCRIPTIONS_TABLE_SQL}
"""


@dataclass(frozen=True)
class UserRecord:
    """Row from the `users` table."""

    id: int
    display_name: str
    username: str = ""
    created_at: str = ""
    last_login_at: str | None = None


@dataclass(frozen=True)
class ClipRecord:
    """Metadata row from the `clips` table."""

    id: int
    clip_id: str
    owner_id: str
    source: ClipSource
    status: ClipStatus
    mime_type: str
    original_filename: str | None
    duration_seconds: float
    byte_size: int
    sha256: str
    created_at: str
    title: str | None = None
    description: str | None = None
    transcript: str | None = None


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


@dataclass(frozen=True)
class FollowRecord:
    """Row from the `follows` table."""

    id: int
    follower_id: str
    followed_id: str
    created_at: str


@dataclass(frozen=True)
class CommentRecord:
    """Row from the `comments` table."""

    id: int
    user_id: str
    clip_id: str
    text: str
    created_at: str


@dataclass(frozen=True)
class LikeRecord:
    """Row from the `likes` table."""

    id: int
    user_id: str
    clip_id: str
    created_at: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def ensure_sqlite_version() -> None:
    """Refuse to start if the runtime SQLite library predates STRICT tables (3.37.0)."""
    if sqlite3.sqlite_version_info < MIN_SQLITE_VERSION:
        raise RuntimeError(
            f"SQLite >= 3.37.0 required for STRICT tables, found {sqlite3.sqlite_version}"
        )


_USER_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)


def new_user_id() -> str:
    """Return a fresh UUIDv7 user identifier (time-ordered, so inserts stay local)."""
    return str(uuid.uuid7())


def _legacy_user_uuid(raw: str) -> str:
    """Map a pre-UUID user id ('user-1', '1', '4') to the UUID it now owns."""
    cleaned = raw.strip()
    if cleaned in {"1", "user-1", MOCK_USER_ID}:
        return MOCK_USER_ID
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"yappify:user:{cleaned}"))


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


# SQLite 3.51.0 and 3.51.1 can deadlock in the unix VFS when one thread opens the database while another
# closes it (fixed in 3.51.2, https://sqlite.org/news.html). Every call here opens its own connection, and
# the S-11 worker runs alongside request threads, so the raw open and close calls are serialized. Queries
# are not: the lock is held only for the duration of sqlite3.connect() and Connection.close().
_OPEN_CLOSE_LOCK = threading.Lock()


def _close(conn: sqlite3.Connection) -> None:
    with _OPEN_CLOSE_LOCK:
        conn.close()


def connect(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite connection configured with WAL, foreign keys, and busy timeout."""
    ensure_sqlite_version()
    with _OPEN_CLOSE_LOCK:
        conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS};")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
    except Exception:
        _close(conn)
        raise
    return conn


@contextmanager
def _open_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
    finally:
        _close(conn)


def _rollback_quietly(conn: sqlite3.Connection) -> None:
    if conn.in_transaction:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass


def _table_columns(conn: sqlite3.Connection, table: str) -> dict[str, sqlite3.Row]:
    return {
        str(row["name"]): row
        for row in conn.execute(f"PRAGMA table_info({table});").fetchall()
    }


def _needs_uuid_migration(conn: sqlite3.Connection, tables: set[str]) -> bool:
    """Return True when any user-id column is not UUID text."""
    if _table_columns(conn, "users")["id"]["type"].upper() != "TEXT":
        return True
    for row in conn.execute("SELECT id FROM users;").fetchall():
        if not _USER_UUID_RE.match(str(row["id"])):
            return True
    for table, column in (
        ("clips", "owner_id"),
        ("follows", "follower_id"),
        ("follows", "followed_id"),
        ("comments", "user_id"),
        ("likes", "user_id"),
    ):
        if table in tables and _table_columns(conn, table)[column]["type"].upper() != "TEXT":
            return True
    return False


def _migrate_existing_tables(conn: sqlite3.Connection) -> None:
    """Upgrade legacy integer/`user-1` identity columns to UUID text (docs §11)."""
    tables = {
        str(row["name"])
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table';"
        ).fetchall()
    }
    if "users" not in tables:
        return

    missing_clip_title = "clips" in tables and "title" not in _table_columns(conn, "clips")
    if not (_needs_uuid_migration(conn, tables) or missing_clip_title):
        return

    conn.execute("PRAGMA foreign_keys = OFF;")
    conn.execute("BEGIN IMMEDIATE;")
    try:
        conn.execute(
            _USERS_TABLE_SQL.replace(
                "CREATE TABLE IF NOT EXISTS users", "CREATE TABLE users_new"
            )
        )
        for row in conn.execute("SELECT * FROM users;").fetchall():
            keys = set(row.keys())
            new_id = _legacy_user_uuid(str(row["id"]))
            username = (
                str(row["username"])
                if "username" in keys
                else (MOCK_USER_USERNAME if new_id == MOCK_USER_ID else new_id)
            )
            conn.execute(
                """
                INSERT INTO users_new (id, username, display_name, created_at, last_login_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    new_id,
                    username,
                    str(row["display_name"]) if "display_name" in keys else username,
                    str(row["created_at"]) if "created_at" in keys else MOCK_USER_CREATED_AT,
                    row["last_login_at"] if "last_login_at" in keys else None,
                ),
            )
        conn.execute("DROP TABLE users;")
        conn.execute("ALTER TABLE users_new RENAME TO users;")

        if "clips" in tables:
            conn.execute(
                _CLIPS_TABLE_SQL.split("CREATE UNIQUE INDEX")[0].replace(
                    "CREATE TABLE IF NOT EXISTS clips", "CREATE TABLE clips_new"
                )
            )
            for row in conn.execute("SELECT * FROM clips;").fetchall():
                keys = set(row.keys())
                conn.execute(
                    """
                    INSERT INTO clips_new (
                      id, owner_id, source, status, title, description, transcript,
                      mime_type, original_filename, duration_seconds, byte_size, sha256, audio, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(row["id"]),
                        _legacy_user_uuid(str(row["owner_id"])),
                        row["source"],
                        row["status"],
                        row["title"] if "title" in keys else None,
                        row["description"] if "description" in keys else None,
                        row["transcript"] if "transcript" in keys else None,
                        row["mime_type"],
                        row["original_filename"],
                        row["duration_seconds"],
                        row["byte_size"],
                        row["sha256"],
                        row["audio"],
                        row["created_at"],
                    ),
                )
            conn.execute("DROP TABLE clips;")
            conn.execute("ALTER TABLE clips_new RENAME TO clips;")
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_clips_current_slot
                  ON clips(owner_id, source)
                  WHERE source IN ('recording', 'upload');
                """
            )

        for table, create_sql, columns, user_columns in (
            (
                "follows",
                _FOLLOWS_TABLE_SQL,
                ("id", "follower_id", "followed_id", "created_at"),
                ("follower_id", "followed_id"),
            ),
            (
                "comments",
                _COMMENTS_TABLE_SQL,
                ("id", "user_id", "clip_id", "text", "created_at"),
                ("user_id",),
            ),
            (
                "likes",
                _LIKES_TABLE_SQL,
                ("id", "user_id", "clip_id", "created_at"),
                ("user_id",),
            ),
        ):
            if table not in tables:
                continue
            present = _table_columns(conn, table)
            conn.execute(
                create_sql.replace(
                    f"CREATE TABLE IF NOT EXISTS {table}", f"CREATE TABLE {table}_new"
                )
            )
            insert_columns = [column for column in columns if column in present]
            placeholders = ", ".join("?" for _ in insert_columns)
            for row in conn.execute(f"SELECT * FROM {table};").fetchall():  # noqa: S608
                values = []
                for column in insert_columns:
                    value = row[column]
                    values.append(
                        _legacy_user_uuid(str(value)) if column in user_columns else value
                    )
                conn.execute(
                    f"INSERT INTO {table}_new ({', '.join(insert_columns)}) "
                    f"VALUES ({placeholders})",
                    tuple(values),
                )
            conn.execute(f"DROP TABLE {table};")
            conn.execute(f"ALTER TABLE {table}_new RENAME TO {table};")

        conn.execute("COMMIT;")
    except Exception:
        _rollback_quietly(conn)
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON;")


def init_db(db_path: Path) -> None:
    """Create parent directory, migrate if needed, apply STRICT schema, and seed user 1."""
    ensure_sqlite_version()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _open_connection(db_path) as conn:
        _migrate_existing_tables(conn)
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


# ---------------------------------------------------------------------------
# Users repository
# ---------------------------------------------------------------------------

def _row_to_user_record(row: sqlite3.Row) -> UserRecord:
    return UserRecord(
        id=str(row["id"]),
        username=str(row["username"]),
        display_name=str(row["display_name"]),
        created_at=str(row["created_at"]),
        last_login_at=(
            str(row["last_login_at"]) if row["last_login_at"] is not None else None
        ),
    )


def get_user(db_path: Path, user_id: str = MOCK_USER_ID) -> UserRecord | None:
    """Fetch a user record by integer id."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, display_name, created_at, last_login_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return _row_to_user_record(row) if row is not None else None


def get_user_by_username(db_path: Path, username: str) -> UserRecord | None:
    """Fetch a user record by username."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, display_name, created_at, last_login_at FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        return _row_to_user_record(row) if row is not None else None


def create_user(
    db_path: Path,
    *,
    username: str,
    display_name: str | None = None,
) -> UserRecord:
    """Create a new user row with a generated UUIDv7 id; raise ApiError(CONFLICT) on duplicate username."""
    resolved_display = display_name if display_name is not None else username
    created_at = _utc_now_iso()

    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            existing_name = conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone()
            if existing_name is not None:
                raise ApiError("CONFLICT", 409, message="Username is already taken.")

            new_id = new_user_id()
            conn.execute(
                """
                INSERT INTO users (id, username, display_name, created_at, last_login_at)
                VALUES (?, ?, ?, ?, NULL)
                """,
                (new_id, username, resolved_display, created_at),
            )

            row = conn.execute(
                "SELECT id, username, display_name, created_at, last_login_at FROM users WHERE id = ?",
                (new_id,),
            ).fetchone()
            if row is None:
                raise ApiError("STORAGE_FAILED", 500)
            conn.execute("COMMIT;")
            return _row_to_user_record(row)
        except Exception:
            _rollback_quietly(conn)
            raise


def record_user_login(
    db_path: Path,
    *,
    username: str | None = None,
    user_id: str | None = None,
) -> UserRecord | None:
    """Update last_login_at for a user identified by username or id and return the updated row."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            if user_id is not None:
                row = conn.execute(
                    "SELECT id FROM users WHERE id = ?", (user_id,)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT id FROM users WHERE username = ?", (username,)
                ).fetchone()
            if row is None:
                conn.execute("ROLLBACK;")
                return None

            target_id = str(row["id"])
            login_at = _utc_now_iso()
            conn.execute(
                "UPDATE users SET last_login_at = ? WHERE id = ?",
                (login_at, target_id),
            )
            updated = conn.execute(
                "SELECT id, username, display_name, created_at, last_login_at FROM users WHERE id = ?",
                (target_id,),
            ).fetchone()
            if updated is None:
                raise ApiError("STORAGE_FAILED", 500)
            conn.execute("COMMIT;")
            return _row_to_user_record(updated)
        except Exception:
            _rollback_quietly(conn)
            raise


def list_users(
    db_path: Path,
    *,
    page: int,
    page_size: int,
) -> tuple[list[UserRecord], int]:
    """Return a page of users and the total user count."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        total = int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
        rows = conn.execute(
            """
            SELECT id, username, display_name, created_at, last_login_at
            FROM users
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (page_size, offset),
        ).fetchall()
        return [_row_to_user_record(r) for r in rows], total


def update_user(
    db_path: Path,
    *,
    user_id: str,
    username: str | None = None,
    display_name: str | None = None,
) -> UserRecord | None:
    """Update username and/or display_name for a user."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            existing = conn.execute(
                "SELECT id, username, display_name, created_at, last_login_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if existing is None:
                conn.execute("ROLLBACK;")
                return None

            new_username = username if username is not None else str(existing["username"])
            new_display = (
                display_name
                if display_name is not None
                else (
                    username
                    if username is not None
                    and str(existing["display_name"]) == str(existing["username"])
                    else str(existing["display_name"])
                )
            )

            if new_username != str(existing["username"]):
                collision = conn.execute(
                    "SELECT 1 FROM users WHERE username = ? AND id <> ?",
                    (new_username, user_id),
                ).fetchone()
                if collision is not None:
                    raise ApiError("CONFLICT", 409, message="Username is already taken.")

            conn.execute(
                "UPDATE users SET username = ?, display_name = ? WHERE id = ?",
                (new_username, new_display, user_id),
            )
            updated = conn.execute(
                "SELECT id, username, display_name, created_at, last_login_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if updated is None:
                raise ApiError("STORAGE_FAILED", 500)
            conn.execute("COMMIT;")
            return _row_to_user_record(updated)
        except Exception:
            _rollback_quietly(conn)
            raise


def delete_user(db_path: Path, *, user_id: str) -> bool:
    """Delete a user by id (cascading clips, follows, comments, likes)."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.execute("COMMIT;")
            return cursor.rowcount > 0
        except Exception:
            _rollback_quietly(conn)
            raise


# ---------------------------------------------------------------------------
# Follows repository
# ---------------------------------------------------------------------------

def _row_to_follow_record(row: sqlite3.Row) -> FollowRecord:
    return FollowRecord(
        id=int(row["id"]),
        follower_id=str(row["follower_id"]),
        followed_id=str(row["followed_id"]),
        created_at=str(row["created_at"]),
    )


def create_follow(
    db_path: Path,
    *,
    follower_id: str,
    followed_id: str,
) -> FollowRecord:
    """Create a follow relationship between two distinct existing users."""
    if follower_id == followed_id:
        raise ApiError("VALIDATION_ERROR", 422, message="Users cannot follow themselves.")

    created_at = _utc_now_iso()
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            target = conn.execute(
                "SELECT 1 FROM users WHERE id = ?", (followed_id,)
            ).fetchone()
            if target is None:
                raise ApiError("USER_NOT_FOUND", 404)

            existing = conn.execute(
                "SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?",
                (follower_id, followed_id),
            ).fetchone()
            if existing is not None:
                raise ApiError("CONFLICT", 409, message="Already following this user.")

            cursor = conn.execute(
                "INSERT INTO follows (follower_id, followed_id, created_at) VALUES (?, ?, ?)",
                (follower_id, followed_id, created_at),
            )
            new_id = cursor.lastrowid
            if new_id is None:
                raise ApiError("STORAGE_FAILED", 500)
            row = conn.execute(
                "SELECT id, follower_id, followed_id, created_at FROM follows WHERE id = ?",
                (new_id,),
            ).fetchone()
            if row is None:
                raise ApiError("STORAGE_FAILED", 500)
            conn.execute("COMMIT;")
            return _row_to_follow_record(row)
        except Exception:
            _rollback_quietly(conn)
            raise


def delete_follow(
    db_path: Path,
    *,
    follower_id: str,
    followed_id: str,
) -> bool:
    """Remove a follow relationship; raises USER_NOT_FOUND if target user doesn't exist."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            target = conn.execute(
                "SELECT 1 FROM users WHERE id = ?", (followed_id,)
            ).fetchone()
            if target is None:
                raise ApiError("USER_NOT_FOUND", 404)

            cursor = conn.execute(
                "DELETE FROM follows WHERE follower_id = ? AND followed_id = ?",
                (follower_id, followed_id),
            )
            conn.execute("COMMIT;")
            return cursor.rowcount > 0
        except Exception:
            _rollback_quietly(conn)
            raise


def list_followers(
    db_path: Path,
    *,
    user_id: str,
    page: int,
    page_size: int,
) -> tuple[list[FollowRecord], int]:
    """List follow records where `followed_id == user_id`."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
            raise ApiError("USER_NOT_FOUND", 404)
        total = int(
            conn.execute(
                "SELECT COUNT(*) FROM follows WHERE followed_id = ?", (user_id,)
            ).fetchone()[0]
        )
        rows = conn.execute(
            """
            SELECT id, follower_id, followed_id, created_at
            FROM follows
            WHERE followed_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset),
        ).fetchall()
        return [_row_to_follow_record(r) for r in rows], total


def list_following(
    db_path: Path,
    *,
    user_id: str,
    page: int,
    page_size: int,
) -> tuple[list[FollowRecord], int]:
    """List follow records where `follower_id == user_id`."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
            raise ApiError("USER_NOT_FOUND", 404)
        total = int(
            conn.execute(
                "SELECT COUNT(*) FROM follows WHERE follower_id = ?", (user_id,)
            ).fetchone()[0]
        )
        rows = conn.execute(
            """
            SELECT id, follower_id, followed_id, created_at
            FROM follows
            WHERE follower_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset),
        ).fetchall()
        return [_row_to_follow_record(r) for r in rows], total


# ---------------------------------------------------------------------------
# Clips repository (legacy E3-E8 slots + revamped multi-clip uploads)
# ---------------------------------------------------------------------------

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
        title=str(row["title"]) if row["title"] is not None else None,
        description=(
            str(row["description"]) if row["description"] is not None else None
        ),
        transcript=str(row["transcript"]) if row["transcript"] is not None else None,
    )


def _verify_inserted_clip(
    conn: sqlite3.Connection,
    new_id: int,
    *,
    expected_byte_size: int,
    expected_digest: str,
) -> ClipRecord:
    row = conn.execute(
        """
        SELECT id, owner_id, source, status, title, description, transcript,
               mime_type, original_filename, duration_seconds, byte_size,
               sha256, audio, created_at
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
        len(stored_bytes) != expected_byte_size
        or str(row["sha256"]) != expected_digest
        or stored_digest != expected_digest
    ):
        raise ApiError("STORAGE_FAILED", 500)
    return _row_to_clip_record(row)


def replace_clip(
    db_path: Path,
    *,
    owner_id: str = MOCK_USER_ID,
    source: Literal["recording", "upload"],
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
    created_at = _utc_now_iso()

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
                    owner_id, source, status, title, description, transcript,
                    mime_type, original_filename, duration_seconds,
                    byte_size, sha256, audio, created_at
                ) VALUES (?, ?, 'unpublished', NULL, NULL, NULL, ?, ?, ?, ?, ?, ?, ?)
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

            record = _verify_inserted_clip(
                conn,
                new_id,
                expected_byte_size=byte_size,
                expected_digest=digest,
            )
            conn.execute("COMMIT;")
            return record
        except Exception:
            _rollback_quietly(conn)
            raise


def create_clip(
    db_path: Path,
    *,
    user_id: str,
    title: str,
    description: str | None,
    transcript: str | None,
    mime_type: str,
    original_filename: str,
    duration_seconds: float,
    audio: bytes,
    expected_sha256: str | None = None,
) -> ClipRecord:
    """Persist a new uploaded audio clip with SHA-256 read-back verification."""
    digest = hashlib.sha256(audio).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ApiError("STORAGE_FAILED", 500)

    byte_size = len(audio)
    created_at = _utc_now_iso()

    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            cursor = conn.execute(
                """
                INSERT INTO clips (
                    owner_id, source, status, title, description, transcript,
                    mime_type, original_filename, duration_seconds,
                    byte_size, sha256, audio, created_at
                ) VALUES (?, 'clip', 'published', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    title,
                    description,
                    transcript,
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

            record = _verify_inserted_clip(
                conn,
                new_id,
                expected_byte_size=byte_size,
                expected_digest=digest,
            )
            conn.execute("COMMIT;")
            return record
        except Exception:
            _rollback_quietly(conn)
            raise


def clip_interaction_summary(
    db_path: Path,
    *,
    clip_ids: Sequence[int],
    viewer_id: str | None,
) -> dict[int, tuple[int, int, bool]]:
    """Return `{clip_id: (like_count, comment_count, liked_by_me)}` for a page of clips.

    Three indexed queries regardless of page size, so a feed page costs the same as one clip.
    `liked_by_me` is always False for an anonymous viewer (viewer_id is None).
    """
    if not clip_ids:
        return {}
    marks = ", ".join("?" for _ in clip_ids)
    params = tuple(clip_ids)
    summary = {clip_id: [0, 0, False] for clip_id in clip_ids}
    with _open_connection(db_path) as conn:
        for clip_id, count in conn.execute(
            f"SELECT clip_id, COUNT(*) FROM likes WHERE clip_id IN ({marks}) GROUP BY clip_id",
            params,
        ):
            summary[int(clip_id)][0] = int(count)
        for clip_id, count in conn.execute(
            f"SELECT clip_id, COUNT(*) FROM comments WHERE clip_id IN ({marks}) GROUP BY clip_id",
            params,
        ):
            summary[int(clip_id)][1] = int(count)
        if viewer_id is not None:
            for (clip_id,) in conn.execute(
                f"SELECT clip_id FROM likes WHERE user_id = ? AND clip_id IN ({marks})",
                (viewer_id, *params),
            ):
                summary[int(clip_id)][2] = True
    return {clip_id: (v[0], v[1], v[2]) for clip_id, v in summary.items()}


def get_clip(
    db_path: Path,
    *,
    clip_id: int,
    only_published_clips: bool = True,
) -> ClipRecord | None:
    """Fetch metadata for a clip by numeric id."""
    with _open_connection(db_path) as conn:
        where = "id = ? AND source = 'clip'" if only_published_clips else "id = ?"
        row = conn.execute(
            f"""
            SELECT id, owner_id, source, status, title, description, transcript,
                   mime_type, original_filename, duration_seconds, byte_size,
                   sha256, created_at
            FROM clips
            WHERE {where}
            """,
            (clip_id,),
        ).fetchone()
        return _row_to_clip_record(row) if row is not None else None


def list_clips(
    db_path: Path,
    *,
    page: int,
    page_size: int,
    user_id: str | None = None,
) -> tuple[list[ClipRecord], int]:
    """Return a paginated list of uploaded clips (optionally filtered by user_id)."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if user_id is not None:
            if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
                raise ApiError("USER_NOT_FOUND", 404)
            total = int(
                conn.execute(
                    "SELECT COUNT(*) FROM clips WHERE source = 'clip' AND owner_id = ?",
                    (user_id,),
                ).fetchone()[0]
            )
            rows = conn.execute(
                """
                SELECT id, owner_id, source, status, title, description, transcript,
                       mime_type, original_filename, duration_seconds, byte_size,
                       sha256, created_at
                FROM clips
                WHERE source = 'clip' AND owner_id = ?
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, page_size, offset),
            ).fetchall()
        else:
            total = int(
                conn.execute(
                    "SELECT COUNT(*) FROM clips WHERE source = 'clip'"
                ).fetchone()[0]
            )
            rows = conn.execute(
                """
                SELECT id, owner_id, source, status, title, description, transcript,
                       mime_type, original_filename, duration_seconds, byte_size,
                       sha256, created_at
                FROM clips
                WHERE source = 'clip'
                ORDER BY id DESC
                LIMIT ? OFFSET ?
                """,
                (page_size, offset),
            ).fetchall()
        return [_row_to_clip_record(r) for r in rows], total


def delete_clip(
    db_path: Path,
    *,
    clip_id: int,
    user_id: str,
) -> None:
    """Delete a clip by numeric id after verifying existence and ownership."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            row = conn.execute(
                "SELECT owner_id FROM clips WHERE id = ? AND source = 'clip'",
                (clip_id,),
            ).fetchone()
            if row is None:
                raise ApiError("CLIP_NOT_FOUND", 404)
            if str(row["owner_id"]) != user_id:
                raise ApiError("FORBIDDEN", 403)
            conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
            conn.execute("COMMIT;")
        except Exception:
            _rollback_quietly(conn)
            raise


def get_current_clip(
    db_path: Path,
    *,
    owner_id: str = MOCK_USER_ID,
    source: Literal["recording", "upload"],
) -> ClipRecord | None:
    """Fetch the current clip metadata for (owner_id, source), or None."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, owner_id, source, status, title, description, transcript,
                   mime_type, original_filename, duration_seconds, byte_size,
                   sha256, created_at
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
    source: Literal["recording", "upload"],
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
    """Fetch audio bytes for a published clip or an owned slot clip, verifying SHA-256."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, owner_id, mime_type, byte_size, sha256, audio
            FROM clips
            WHERE id = ? AND (source = 'clip' OR owner_id = ?)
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


# ---------------------------------------------------------------------------
# Transcriptions repository (S-11; docs/design/S-11.md §5–§6)
# ---------------------------------------------------------------------------

TranscriptionStatus = Literal["pending", "processing", "completed", "failed"]


@dataclass(frozen=True)
class TranscriptionRecord:
    """Row from the `transcriptions` table."""

    clip_id: int
    status: TranscriptionStatus
    text: str | None
    no_speech: bool
    language: str | None
    language_probability: float | None
    model: str | None
    error_code: str | None
    attempts: int
    updated_at: str
    completed_at: str | None


@dataclass(frozen=True)
class TranscriptionJob:
    """A claimed job. `claim_token` fences every result write for this claim."""

    id: int
    clip_id: int
    audio_sha256: str
    claim_token: str
    attempts: int


@dataclass(frozen=True)
class JobAudio:
    """Stored audio for a job, read without modification."""

    audio: bytes
    sha256: str
    duration_seconds: float


_TRANSCRIPTION_COLUMNS = """
    clip_id, status, text, no_speech, language, language_probability, model,
    error_code, attempts, updated_at, completed_at
"""

# A result is written only while the claim is still current and the clip still holds the same audio.
_FENCE_SQL = """
    WHERE id = ? AND clip_id = ? AND status = 'processing' AND claim_token = ?
      AND audio_sha256 = (SELECT sha256 FROM clips WHERE clips.id = transcriptions.clip_id)
"""


def _row_to_transcription(row: sqlite3.Row) -> TranscriptionRecord:
    return TranscriptionRecord(
        clip_id=int(row["clip_id"]),
        status=row["status"],
        text=row["text"],
        no_speech=bool(row["no_speech"]),
        language=row["language"],
        language_probability=(
            float(row["language_probability"]) if row["language_probability"] is not None else None
        ),
        model=row["model"],
        error_code=row["error_code"],
        attempts=int(row["attempts"]),
        updated_at=str(row["updated_at"]),
        completed_at=row["completed_at"],
    )


def get_visible_clip_owner(db_path: Path, *, clip_id: int, viewer_id: str) -> str | None:
    """Return the owner of a clip the viewer may see (E8 rule: published, or own slot clip)."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            "SELECT owner_id FROM clips WHERE id = ? AND (source = 'clip' OR owner_id = ?)",
            (clip_id, viewer_id),
        ).fetchone()
        return row["owner_id"] if row is not None else None


def get_transcription(db_path: Path, *, clip_id: int) -> TranscriptionRecord | None:
    """Fetch the transcription row for a clip, or None when no job exists yet."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            f"SELECT {_TRANSCRIPTION_COLUMNS} FROM transcriptions WHERE clip_id = ?",
            (clip_id,),
        ).fetchone()
        return _row_to_transcription(row) if row is not None else None


def enqueue_transcription(db_path: Path, *, clip_id: int) -> bool:
    """Create a pending job for an existing clip without one. Returns True if a row was created."""
    now = _utc_now_iso()
    with _open_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at)
            SELECT id, sha256, 'pending', ?, ? FROM clips WHERE id = ?
            """,
            (now, now, clip_id),
        )
        return cursor.rowcount > 0


def backfill_transcriptions(db_path: Path) -> int:
    """Create pending jobs for every clip that has none (reads ids and digests, never audio)."""
    now = _utc_now_iso()
    with _open_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at)
            SELECT c.id, c.sha256, 'pending', ?, ? FROM clips c
            WHERE NOT EXISTS (SELECT 1 FROM transcriptions t WHERE t.clip_id = c.id)
            ORDER BY c.id
            """,
            (now, now),
        )
        return max(cursor.rowcount, 0)


def recover_transcriptions(db_path: Path, *, max_attempts: int) -> tuple[int, int]:
    """Startup recovery: requeue orphaned `processing` jobs, or fail them after max_attempts."""
    now = _utc_now_iso()
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            interrupted = conn.execute(
                """
                UPDATE transcriptions
                SET status = 'failed', claim_token = NULL, error_code = 'INTERRUPTED', updated_at = ?
                WHERE status = 'processing' AND attempts >= ?
                """,
                (now, max_attempts),
            ).rowcount
            requeued = conn.execute(
                """
                UPDATE transcriptions
                SET status = 'pending', claim_token = NULL, started_at = NULL, updated_at = ?
                WHERE status = 'processing'
                """,
                (now,),
            ).rowcount
            conn.execute("COMMIT;")
            return requeued, interrupted
        except Exception:
            _rollback_quietly(conn)
            raise


def sweep_stale_transcriptions(db_path: Path) -> int:
    """Delete rows whose recorded audio digest no longer matches their clip (backfill requeues)."""
    with _open_connection(db_path) as conn:
        cursor = conn.execute(
            """
            DELETE FROM transcriptions
            WHERE audio_sha256 <> (SELECT sha256 FROM clips WHERE clips.id = transcriptions.clip_id)
            """
        )
        return max(cursor.rowcount, 0)


def claim_next_transcription(db_path: Path) -> TranscriptionJob | None:
    """Atomically move the oldest pending job to processing with a fresh claim token."""
    now = _utc_now_iso()
    token = uuid.uuid4().hex
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            row = conn.execute(
                """
                UPDATE transcriptions
                SET status = 'processing', claim_token = ?, attempts = attempts + 1,
                    started_at = ?, updated_at = ?
                WHERE id = (SELECT id FROM transcriptions WHERE status = 'pending' ORDER BY id LIMIT 1)
                RETURNING id, clip_id, audio_sha256, attempts
                """,
                (token, now, now),
            ).fetchone()
            conn.execute("COMMIT;")
        except Exception:
            _rollback_quietly(conn)
            raise
        if row is None:
            return None
        return TranscriptionJob(
            id=int(row["id"]),
            clip_id=int(row["clip_id"]),
            audio_sha256=str(row["audio_sha256"]),
            claim_token=token,
            attempts=int(row["attempts"]),
        )


def get_job_audio(db_path: Path, *, clip_id: int) -> JobAudio | None:
    """Read a clip's stored audio, digest and duration for transcription (read-only)."""
    with _open_connection(db_path) as conn:
        row = conn.execute(
            "SELECT audio, sha256, duration_seconds FROM clips WHERE id = ?",
            (clip_id,),
        ).fetchone()
        if row is None:
            return None
        return JobAudio(
            audio=bytes(row["audio"]),
            sha256=str(row["sha256"]),
            duration_seconds=float(row["duration_seconds"]),
        )


def complete_transcription(
    db_path: Path,
    job: TranscriptionJob,
    *,
    text: str,
    no_speech: bool,
    language: str | None,
    language_probability: float | None,
    model: str,
) -> bool:
    """Fenced write of a successful result. Returns False if the claim is stale (result discarded)."""
    now = _utc_now_iso()
    with _open_connection(db_path) as conn:
        cursor = conn.execute(
            f"""
            UPDATE transcriptions
            SET status = 'completed', claim_token = NULL, text = ?, no_speech = ?, language = ?,
                language_probability = ?, model = ?, error_code = NULL, completed_at = ?, updated_at = ?
            {_FENCE_SQL}
            """,
            (
                "" if no_speech else text,
                1 if no_speech else 0,
                None if no_speech else language,
                None if no_speech else language_probability,
                model,
                now,
                now,
                job.id,
                job.clip_id,
                job.claim_token,
            ),
        )
        return cursor.rowcount == 1


def fail_transcription(db_path: Path, job: TranscriptionJob, *, error_code: str) -> bool:
    """Fenced write of a failure. Returns False if the claim is stale (result discarded)."""
    if error_code not in TRANSCRIPTION_ERROR_CODES:
        error_code = "INFERENCE_FAILED"
    now = _utc_now_iso()
    with _open_connection(db_path) as conn:
        cursor = conn.execute(
            f"""
            UPDATE transcriptions
            SET status = 'failed', claim_token = NULL, error_code = ?, text = NULL, no_speech = 0,
                language = NULL, language_probability = NULL, completed_at = NULL, updated_at = ?
            {_FENCE_SQL}
            """,
            (error_code, now, job.id, job.clip_id, job.claim_token),
        )
        return cursor.rowcount == 1


def request_transcription(db_path: Path, *, clip_id: int) -> tuple[TranscriptionRecord | None, str | None]:
    """Create a job for a clip without one, or reset a failed job to pending.

    Returns (record, None) on success, or (None, current_status) when the job is not retryable.
    """
    now = _utc_now_iso()
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            row = conn.execute(
                "SELECT status FROM transcriptions WHERE clip_id = ?", (clip_id,)
            ).fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO transcriptions (clip_id, audio_sha256, status, created_at, updated_at)
                    SELECT id, sha256, 'pending', ?, ? FROM clips WHERE id = ?
                    """,
                    (now, now, clip_id),
                )
            elif row["status"] == "failed":
                conn.execute(
                    """
                    UPDATE transcriptions
                    SET status = 'pending', attempts = 0, error_code = NULL, claim_token = NULL,
                        started_at = NULL, updated_at = ?
                    WHERE clip_id = ?
                    """,
                    (now, clip_id),
                )
            else:
                conn.execute("COMMIT;")
                return None, str(row["status"])
            record = conn.execute(
                f"SELECT {_TRANSCRIPTION_COLUMNS} FROM transcriptions WHERE clip_id = ?",
                (clip_id,),
            ).fetchone()
            conn.execute("COMMIT;")
            return (_row_to_transcription(record) if record is not None else None), None
        except Exception:
            _rollback_quietly(conn)
            raise


# ---------------------------------------------------------------------------
# Comments and Likes repositories
# ---------------------------------------------------------------------------

def _row_to_comment_record(row: sqlite3.Row) -> CommentRecord:
    return CommentRecord(
        id=int(row["id"]),
        user_id=str(row["user_id"]),
        clip_id=format_clip_id(int(row["clip_id"])),
        text=str(row["text"]),
        created_at=str(row["created_at"]),
    )


def _row_to_like_record(row: sqlite3.Row) -> LikeRecord:
    return LikeRecord(
        id=int(row["id"]),
        user_id=str(row["user_id"]),
        clip_id=format_clip_id(int(row["clip_id"])),
        created_at=str(row["created_at"]),
    )


def create_comment(
    db_path: Path,
    *,
    user_id: str,
    clip_id: int,
    text: str,
) -> CommentRecord:
    """Add a comment to a clip."""
    created_at = _utc_now_iso()
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            clip_row = conn.execute(
                "SELECT 1 FROM clips WHERE id = ? AND source = 'clip'", (clip_id,)
            ).fetchone()
            if clip_row is None:
                raise ApiError("CLIP_NOT_FOUND", 404)

            cursor = conn.execute(
                "INSERT INTO comments (user_id, clip_id, text, created_at) VALUES (?, ?, ?, ?)",
                (user_id, clip_id, text, created_at),
            )
            new_id = cursor.lastrowid
            if new_id is None:
                raise ApiError("STORAGE_FAILED", 500)
            row = conn.execute(
                "SELECT id, user_id, clip_id, text, created_at FROM comments WHERE id = ?",
                (new_id,),
            ).fetchone()
            if row is None:
                raise ApiError("STORAGE_FAILED", 500)
            conn.execute("COMMIT;")
            return _row_to_comment_record(row)
        except Exception:
            _rollback_quietly(conn)
            raise


def list_clip_comments(
    db_path: Path,
    *,
    clip_id: int,
    page: int,
    page_size: int,
) -> tuple[list[CommentRecord], int]:
    """List paginated comments for a clip."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if (
            conn.execute(
                "SELECT 1 FROM clips WHERE id = ? AND source = 'clip'", (clip_id,)
            ).fetchone()
            is None
        ):
            raise ApiError("CLIP_NOT_FOUND", 404)
        total = int(
            conn.execute(
                "SELECT COUNT(*) FROM comments WHERE clip_id = ?", (clip_id,)
            ).fetchone()[0]
        )
        rows = conn.execute(
            """
            SELECT id, user_id, clip_id, text, created_at
            FROM comments
            WHERE clip_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (clip_id, page_size, offset),
        ).fetchall()
        return [_row_to_comment_record(r) for r in rows], total


def list_user_comments(
    db_path: Path,
    *,
    user_id: str,
    page: int,
    page_size: int,
) -> tuple[list[CommentRecord], int]:
    """List paginated comments authored by a user."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
            raise ApiError("USER_NOT_FOUND", 404)
        total = int(
            conn.execute(
                "SELECT COUNT(*) FROM comments WHERE user_id = ?", (user_id,)
            ).fetchone()[0]
        )
        rows = conn.execute(
            """
            SELECT id, user_id, clip_id, text, created_at
            FROM comments
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset),
        ).fetchall()
        return [_row_to_comment_record(r) for r in rows], total


def delete_comment(
    db_path: Path,
    *,
    comment_id: int,
    user_id: str,
) -> None:
    """Delete a comment by id after verifying authorship."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            row = conn.execute(
                "SELECT user_id FROM comments WHERE id = ?", (comment_id,)
            ).fetchone()
            if row is None:
                raise ApiError("COMMENT_NOT_FOUND", 404)
            if str(row["user_id"]) != user_id:
                raise ApiError("FORBIDDEN", 403)
            conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
            conn.execute("COMMIT;")
        except Exception:
            _rollback_quietly(conn)
            raise


def _reject_ephemeral_like_owner(user_id: str) -> None:
    """Enforce INV-L1: the backend never stores a like owned by the ephemeral user id."""
    if user_id == get_ephemeral_user_id():
        raise ApiError(
            "FORBIDDEN",
            403,
            message="Ephemeral user ids cannot own stored likes.",
        )


def _require_published_clip(conn: sqlite3.Connection, clip_id: int) -> None:
    """Reject a clip id that is not a published clip (contract v2, likes sub-resource)."""
    row = conn.execute(
        "SELECT 1 FROM clips WHERE id = ? AND source = 'clip'", (clip_id,)
    ).fetchone()
    if row is None:
        raise ApiError("CLIP_NOT_FOUND", 404)


def _clip_like_count(conn: sqlite3.Connection, clip_id: int) -> int:
    """Count committed likes for a clip; callers run it inside the write transaction."""
    row = conn.execute(
        "SELECT COUNT(*) FROM likes WHERE clip_id = ?", (clip_id,)
    ).fetchone()
    return int(row[0])


def ensure_like(
    db_path: Path,
    *,
    user_id: str,
    clip_id: int,
) -> tuple[LikeRecord, int, bool]:
    """Ensure user_id has a like on clip_id (idempotent PUT).

    Returns the like row, the committed like count for the clip, and whether a row was
    created. Repeating the call cannot duplicate a like: the unique `(user_id, clip_id)`
    index backs the existence check, and the count is read inside the same transaction.
    """
    _reject_ephemeral_like_owner(user_id)
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            _require_published_clip(conn, clip_id)
            row = conn.execute(
                "SELECT id, user_id, clip_id, created_at FROM likes"
                " WHERE user_id = ? AND clip_id = ?",
                (user_id, clip_id),
            ).fetchone()
            created = row is None
            if created:
                cursor = conn.execute(
                    "INSERT INTO likes (user_id, clip_id, created_at) VALUES (?, ?, ?)",
                    (user_id, clip_id, _utc_now_iso()),
                )
                new_id = cursor.lastrowid
                if new_id is None:
                    raise ApiError("STORAGE_FAILED", 500)
                row = conn.execute(
                    "SELECT id, user_id, clip_id, created_at FROM likes WHERE id = ?",
                    (new_id,),
                ).fetchone()
                if row is None:
                    raise ApiError("STORAGE_FAILED", 500)
            like_count = _clip_like_count(conn, clip_id)
            conn.execute("COMMIT;")
            return _row_to_like_record(row), like_count, created
        except Exception:
            _rollback_quietly(conn)
            raise


def import_likes(
    db_path: Path,
    *,
    user_id: str,
    clip_ids: list[int],
) -> tuple[list[LikeRecord], int]:
    """Idempotently store likes for user_id across many clips in one transaction.

    Returns the likes that were created plus the number of entries skipped because
    the clip is unknown or the user had already liked it.
    """
    _reject_ephemeral_like_owner(user_id)
    created_at = _utc_now_iso()
    created: list[LikeRecord] = []
    skipped = 0
    # De-duplicate before opening the transaction so a repeated id cannot look like a conflict.
    unique_ids = list(dict.fromkeys(clip_ids))

    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            for clip_id in unique_ids:
                clip_row = conn.execute(
                    "SELECT 1 FROM clips WHERE id = ? AND source = 'clip'", (clip_id,)
                ).fetchone()
                if clip_row is None:
                    skipped += 1
                    continue
                existing = conn.execute(
                    "SELECT 1 FROM likes WHERE user_id = ? AND clip_id = ?",
                    (user_id, clip_id),
                ).fetchone()
                if existing is not None:
                    skipped += 1
                    continue
                cursor = conn.execute(
                    "INSERT INTO likes (user_id, clip_id, created_at) VALUES (?, ?, ?)",
                    (user_id, clip_id, created_at),
                )
                new_id = cursor.lastrowid
                if new_id is None:
                    raise ApiError("STORAGE_FAILED", 500)
                row = conn.execute(
                    "SELECT id, user_id, clip_id, created_at FROM likes WHERE id = ?",
                    (new_id,),
                ).fetchone()
                if row is None:
                    raise ApiError("STORAGE_FAILED", 500)
                created.append(_row_to_like_record(row))
            conn.execute("COMMIT;")
            return created, skipped
        except Exception:
            _rollback_quietly(conn)
            raise


def list_clip_likes(
    db_path: Path,
    *,
    clip_id: int,
    page: int,
    page_size: int,
) -> tuple[list[LikeRecord], int]:
    """List paginated likes for a clip."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if (
            conn.execute(
                "SELECT 1 FROM clips WHERE id = ? AND source = 'clip'", (clip_id,)
            ).fetchone()
            is None
        ):
            raise ApiError("CLIP_NOT_FOUND", 404)
        total = int(
            conn.execute(
                "SELECT COUNT(*) FROM likes WHERE clip_id = ?", (clip_id,)
            ).fetchone()[0]
        )
        rows = conn.execute(
            """
            SELECT id, user_id, clip_id, created_at
            FROM likes
            WHERE clip_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (clip_id, page_size, offset),
        ).fetchall()
        return [_row_to_like_record(r) for r in rows], total


def list_user_likes(
    db_path: Path,
    *,
    user_id: str,
    page: int,
    page_size: int,
) -> tuple[list[LikeRecord], int]:
    """List paginated likes created by a user."""
    offset = (page - 1) * page_size
    with _open_connection(db_path) as conn:
        if conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone() is None:
            raise ApiError("USER_NOT_FOUND", 404)
        total = int(
            conn.execute(
                "SELECT COUNT(*) FROM likes WHERE user_id = ?", (user_id,)
            ).fetchone()[0]
        )
        rows = conn.execute(
            """
            SELECT id, user_id, clip_id, created_at
            FROM likes
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, page_size, offset),
        ).fetchall()
        return [_row_to_like_record(r) for r in rows], total


def delete_like_by_id(
    db_path: Path,
    *,
    like_id: int,
    user_id: str,
) -> None:
    """Delete a like by id after verifying ownership."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            row = conn.execute(
                "SELECT user_id FROM likes WHERE id = ?", (like_id,)
            ).fetchone()
            if row is None:
                raise ApiError("LIKE_NOT_FOUND", 404)
            if str(row["user_id"]) != user_id:
                raise ApiError("FORBIDDEN", 403)
            conn.execute("DELETE FROM likes WHERE id = ?", (like_id,))
            conn.execute("COMMIT;")
        except Exception:
            _rollback_quietly(conn)
            raise


def delete_like_by_user_clip(
    db_path: Path,
    *,
    user_id: str,
    clip_id: int,
) -> int:
    """Ensure the current user has no like on a clip (idempotent DELETE).

    Returns the committed like count for the clip. Removing an absent like is a no-op,
    not an error; only a missing clip is rejected.
    """
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            _require_published_clip(conn, clip_id)
            conn.execute(
                "DELETE FROM likes WHERE user_id = ? AND clip_id = ?",
                (user_id, clip_id),
            )
            like_count = _clip_like_count(conn, clip_id)
            conn.execute("COMMIT;")
            return like_count
        except Exception:
            _rollback_quietly(conn)
            raise


def reset_db(db_path: Path) -> None:
    """Clear all mutable rows and ensure the default mock user seed exists (test mode only)."""
    with _open_connection(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        try:
            conn.execute("DELETE FROM transcriptions;")
            conn.execute("DELETE FROM likes;")
            conn.execute("DELETE FROM comments;")
            conn.execute("DELETE FROM follows;")
            conn.execute("DELETE FROM clips;")
            conn.execute("DELETE FROM users WHERE id <> ?;", (MOCK_USER_ID,))
            conn.execute(
                """
                INSERT OR IGNORE INTO users (id, username, display_name, created_at, last_login_at)
                VALUES (?, ?, ?, ?, NULL)
                """,
                (
                    MOCK_USER_ID,
                    MOCK_USER_USERNAME,
                    MOCK_USER_DISPLAY_NAME,
                    MOCK_USER_CREATED_AT,
                ),
            )
            conn.execute("COMMIT;")
        except Exception:
            _rollback_quietly(conn)
            raise
