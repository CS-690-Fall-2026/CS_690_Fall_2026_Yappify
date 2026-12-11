"""Edge-case tests for backend/app/db.py defensive and error paths."""

from __future__ import annotations

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db
from app.config import MOCK_USER_ID  # noqa: E402
from app.errors import ApiError  # noqa: E402


def test_parse_clip_id_non_string_and_get_user_get_clip_audio_missing(
    tmp_path: Path,
) -> None:
    """parse_clip_id rejects non-strings; get_user and get_clip_audio return None when missing."""
    assert db.parse_clip_id(123) is None  # type: ignore[arg-type]

    db_path = tmp_path / "edges.db"
    db.init_db(db_path)

    db.check_health(db_path)
    assert db.get_user(db_path, user_id=9999) is None
    assert db.get_clip_audio(db_path, clip_id=9999) is None

    with closing(db.connect(db_path)) as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (MOCK_USER_ID,))
    with pytest.raises(sqlite3.OperationalError, match="Seed user missing"):
        db.check_health(db_path)


def test_connect_pragma_failure_and_rollback_quietly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """connect() closes connection on PRAGMA failure; _rollback_quietly ignores ROLLBACK errors."""
    db_path = tmp_path / "conn_err.db"
    closed = False

    class _BadConn:
        row_factory = None
        in_transaction = True

        def execute(self, sql: str) -> None:
            if "PRAGMA" in sql or "ROLLBACK" in sql:
                raise sqlite3.OperationalError("simulated pragma/rollback error")

        def close(self) -> None:
            nonlocal closed
            closed = True

    bad_conn = _BadConn()
    db._rollback_quietly(bad_conn)  # type: ignore[arg-type]

    monkeypatch.setattr(db.sqlite3, "connect", lambda *_a, **_kw: bad_conn)
    with pytest.raises(sqlite3.OperationalError, match="simulated pragma/rollback error"):
        db.connect(db_path)
    assert closed is True


def test_replace_clip_defensive_none_branches_and_delete_reset_rollbacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """replace_clip defends against None lastrowid/row; delete_current_clip and reset_db roll back on error."""
    db_path = tmp_path / "repo_edges.db"
    db.init_db(db_path)

    real_open = db._open_connection

    # Simulate cursor.lastrowid is None inside replace_clip
    class _CursorNoLastRowId:
        lastrowid = None

    class _ConnProxy:
        def __init__(self, inner: sqlite3.Connection, mode: str) -> None:
            self._inner = inner
            self._mode = mode

        @property
        def in_transaction(self) -> bool:
            return self._inner.in_transaction

        def execute(self, sql: str, params: object = ()) -> object:
            if self._mode == "no_lastrowid" and "INSERT INTO clips" in sql:
                return _CursorNoLastRowId()
            if self._mode == "no_row" and "SELECT id, owner_id" in sql:
                return self._inner.execute(
                    "SELECT id, owner_id, source, status, mime_type, original_filename, "
                    "duration_seconds, byte_size, sha256, audio, created_at FROM clips WHERE id = -1"
                )
            if self._mode == "fail_delete" and "DELETE FROM clips" in sql:
                raise sqlite3.OperationalError("delete error")
            return self._inner.execute(sql, params)  # type: ignore[arg-type]

    def _patched_open(mode: str):  # type: ignore[no-untyped-def]
        from contextlib import contextmanager

        @contextmanager
        def _cm():  # type: ignore[no-untyped-def]
            with real_open(db_path) as inner:
                yield _ConnProxy(inner, mode)

        return _cm()

    monkeypatch.setattr(db, "_open_connection", lambda _p: _patched_open("no_lastrowid"))
    with pytest.raises(ApiError) as exc1:
        db.replace_clip(
            db_path,
            source="upload",
            mime_type="audio/wav",
            original_filename="a.wav",
            duration_seconds=1.0,
            audio=b"WAV",
        )
    assert exc1.value.code == "STORAGE_FAILED"

    monkeypatch.setattr(db, "_open_connection", lambda _p: _patched_open("no_row"))
    with pytest.raises(ApiError) as exc2:
        db.replace_clip(
            db_path,
            source="upload",
            mime_type="audio/wav",
            original_filename="a.wav",
            duration_seconds=1.0,
            audio=b"WAV",
        )
    assert exc2.value.code == "STORAGE_FAILED"

    monkeypatch.setattr(db, "_open_connection", lambda _p: _patched_open("fail_delete"))
    with pytest.raises(sqlite3.OperationalError, match="delete error"):
        db.delete_current_clip(db_path, source="upload")

    with pytest.raises(sqlite3.OperationalError, match="delete error"):
        db.reset_db(db_path)
