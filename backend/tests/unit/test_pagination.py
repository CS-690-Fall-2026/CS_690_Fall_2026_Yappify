"""Page slices partition a collection exactly once.

`app/db.py` computes `offset = (page - 1) * page_size` in every listing query. Any
off-by-one in that expression survives a single-page test: SQLite clamps a negative
`OFFSET` to zero, so page 2 silently re-serves page 1 instead of failing loudly.
These tests therefore read *two* pages and require them to be disjoint.
"""

from __future__ import annotations

import io
import sys
import wave
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import create_app  # noqa: E402


def _wav(seconds: float = 0.4, rate: int = 8_000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(b"\x00\x00" * int(rate * seconds))
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "pagination.db"))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    with TestClient(create_app()) as test_client:
        yield test_client


def _user(client: TestClient, username: str) -> str:
    return client.post("/api/users", json={"username": username}).json()["id"]


def _publish(client: TestClient, author: str) -> str:
    resp = client.post(
        "/api/clips",
        headers={"X-User-Id": author},
        data={"title": "paged"},
        files={"file": ("paged.wav", _wav(), "audio/wav")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_feed_pages_partition_the_collection(client: TestClient) -> None:
    author = _user(client, "page_author")
    for _ in range(2):
        _publish(client, author)

    first = client.get("/api/clips", params={"page": 1, "pageSize": 2}).json()
    second = client.get("/api/clips", params={"page": 2, "pageSize": 2}).json()

    total = first["total"]
    assert total >= 3, "the seeded demo clip plus two published clips"
    assert len(first["items"]) == 2
    assert len(second["items"]) == total - 2
    assert {clip["id"] for clip in first["items"]}.isdisjoint(
        {clip["id"] for clip in second["items"]}
    )


def test_comment_pages_partition_the_collection(client: TestClient) -> None:
    author = _user(client, "comment_page_author")
    clip_id = _publish(client, author)
    for text in ("one", "two", "three"):
        created = client.post(
            f"/api/clips/{clip_id}/comments",
            headers={"X-User-Id": author},
            json={"text": text},
        )
        assert created.status_code == 201, created.text

    first = client.get(
        f"/api/clips/{clip_id}/comments", params={"page": 1, "pageSize": 2}
    ).json()
    second = client.get(
        f"/api/clips/{clip_id}/comments", params={"page": 2, "pageSize": 2}
    ).json()

    assert first["total"] == 3
    assert len(first["items"]) == 2
    assert len(second["items"]) == 1
    assert {c["id"] for c in first["items"]}.isdisjoint(
        {c["id"] for c in second["items"]}
    )




def test_like_pages_partition_the_collection(client: TestClient) -> None:
    author = _user(client, "like_page_author")
    clip_id = _publish(client, author)
    for index in range(3):
        reader = _user(client, f"like_page_reader_{index}")
        created = client.put(f"/api/clips/{clip_id}/likes", headers={"X-User-Id": reader})
        assert created.status_code == 201, created.text

    first = client.get(
        f"/api/clips/{clip_id}/likes", params={"page": 1, "pageSize": 2}
    ).json()
    second = client.get(
        f"/api/clips/{clip_id}/likes", params={"page": 2, "pageSize": 2}
    ).json()

    assert first["total"] == 3
    assert len(first["items"]) == 2
    assert len(second["items"]) == 1
    assert {row["id"] for row in first["items"]}.isdisjoint(
        {row["id"] for row in second["items"]}
    )
