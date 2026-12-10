"""API acceptance tests for AC-1 & AC-7 health and mock current user endpoints (E1, E2)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


def test_ac01_ac07_health_and_current_user(client: Any, db_path: Path) -> None:
    """AC-1 & AC-7 (INV-01, INV-16; OQ-12; §3, §5 E1, E2, §7):
    GET /api/health returns 200 `{"status": "ok"}`;
    GET /api/users/me returns 200 `{"id": 1, "displayName": "Demo User"}`;
    and SQLite has seeded user 1 (`demo_user`) in `users` (contract v2, §11).
    """
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    me = client.get("/api/users/me")
    assert me.status_code == 200
    assert me.json() == {"id": 1, "displayName": "Demo User"}

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, display_name FROM users WHERE id = ?",
            (1,),
        ).fetchone()
    assert row == (1, "demo_user", "Demo User")
