"""SQLite 3.51.0/3.51.1 unix-VFS deadlock guard: raw open and close are serialized (app/db.py)."""

from __future__ import annotations

import sqlite3
import sys
import threading
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db  # noqa: E402


def _blocked_while_lock_held(action) -> bool:  # type: ignore[no-untyped-def]
    done = threading.Event()
    with db._OPEN_CLOSE_LOCK:
        worker = threading.Thread(target=lambda: (action(), done.set()), daemon=True)
        worker.start()
        blocked = not done.wait(0.3)
    worker.join(5)
    return blocked and done.is_set()


def test_connect_and_close_wait_for_the_open_close_lock(tmp_path: Path) -> None:
    path = tmp_path / "lock.db"
    db.init_db(path)
    assert _blocked_while_lock_held(lambda: db.connect(path).close())
    conn = sqlite3.connect(path, check_same_thread=False)  # closed from the helper thread
    assert _blocked_while_lock_held(lambda: db._close(conn))


def test_queries_do_not_hold_the_lock(tmp_path: Path) -> None:
    path = tmp_path / "lock.db"
    db.init_db(path)
    with db._open_connection(path) as conn:
        assert not db._OPEN_CLOSE_LOCK.locked()
        conn.execute("SELECT 1").fetchone()
