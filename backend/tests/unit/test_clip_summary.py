"""Interaction summary carried by clip resources (docs/backend-design.md §11)."""

from __future__ import annotations

import io
import sys
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import create_app  # noqa: E402


def _wav(seconds: float = 0.5, rate: int = 8_000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(b"\x00\x00" * int(rate * seconds))
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "summary.db"))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    with TestClient(create_app()) as test_client:
        yield test_client


def _user(client: TestClient, username: str) -> str:
    return client.post("/api/users", json={"username": username}).json()["id"]


def _publish(client: TestClient, user_id: str, title: str = "Summary clip") -> dict[str, object]:
    resp = client.post(
        "/api/clips",
        headers={"X-User-Id": user_id},
        data={"title": title},
        files={"file": ("clip.wav", _wav(), "audio/wav")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_counts_and_viewer_flag_ship_with_the_clip(client: TestClient) -> None:
    author = _user(client, "summary_author")
    reader = _user(client, "summary_reader")
    clip = _publish(client, author)
    clip_id = clip["id"]

    assert client.post(
        f"/api/clips/{clip_id}/likes", headers={"X-User-Id": reader}
    ).status_code == 201
    assert client.post(
        f"/api/clips/{clip_id}/comments",
        headers={"X-User-Id": author},
        json={"text": "first"},
    ).status_code == 201

    liked = next(
        item
        for item in client.get(
            "/api/clips", params={"pageSize": 100}, headers={"X-User-Id": reader}
        ).json()["items"]
        if item["id"] == clip_id
    )
    assert liked["likeCount"] == 1
    assert liked["commentCount"] == 1
    assert liked["likedByMe"] is True
    assert liked["ownerId"] == author

    anonymous = next(
        item
        for item in client.get("/api/clips", params={"pageSize": 100}).json()["items"]
        if item["id"] == clip_id
    )
    assert anonymous["likedByMe"] is False, "an anonymous reader has liked nothing"
    assert anonymous["likeCount"] == 1, "counts do not depend on the viewer"


def test_single_clip_and_user_clips_report_the_same_summary(client: TestClient) -> None:
    author = _user(client, "single_author")
    reader = _user(client, "single_reader")
    clip = _publish(client, author)
    client.post(f"/api/clips/{clip['id']}/likes", headers={"X-User-Id": reader})

    one = client.get(
        f"/api/clips/{clip['id']}", headers={"X-User-Id": reader}
    ).json()
    assert (one["likeCount"], one["likedByMe"]) == (1, True)

    listed = client.get(
        f"/api/users/{author}/clips", headers={"X-User-Id": reader}
    ).json()["items"]
    assert [(item["likeCount"], item["likedByMe"]) for item in listed] == [(1, True)]


def test_empty_page_needs_no_summary_query(client: TestClient) -> None:
    assert client.get("/api/clips", params={"page": 5}).json()["items"] == []


def test_malformed_viewer_header_is_rejected_on_reads(client: TestClient) -> None:
    resp = client.get("/api/clips", headers={"X-User-Id": "not-a-uuid"})
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"
