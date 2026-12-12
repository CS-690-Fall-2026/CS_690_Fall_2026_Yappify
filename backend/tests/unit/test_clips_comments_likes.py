"""Tests for revamped clip uploads (<=60s), listing, deletion, comments, and likes."""

from __future__ import annotations

import io
import math
import struct
import sys
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import config  # noqa: E402
from app.api import clips as clips_api  # noqa: E402
from app.main import create_app  # noqa: E402


def _make_wav(duration_seconds: float, sample_rate: int = 8_000) -> bytes:
    num_samples = round(duration_seconds * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        period = min(sample_rate, num_samples)
        one_sec = bytearray(period * 2)
        for i in range(period):
            val = int(8_000 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
            struct.pack_into("<h", one_sec, i * 2, val)
        full, rem = divmod(num_samples, period)
        wf.writeframesraw(bytes(one_sec) * full + bytes(one_sec[: rem * 2]))
    return buf.getvalue()


_WAV_1S = _make_wav(1.0)
_WAV_60S = _make_wav(60.0)
_WAV_61S = _make_wav(61.0)


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "clips_social.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def test_clip_upload_60s_limit_retrieve_list_and_delete(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    u1 = client.post("/api/users", json={"username": "creator"}).json()["id"]
    u2 = client.post("/api/users", json={"username": "listener"}).json()["id"]

    # Missing auth -> 401
    assert (
        client.post(
            "/api/clips",
            data={"title": "No Auth"},
            files={"file": ("a.wav", _WAV_1S, "audio/wav")},
        ).status_code
        == 401
    )

    # Blank title / blank filename -> 422
    assert (
        client.post(
            "/api/clips",
            headers={"X-User-Id": str(u1)},
            data={"title": "   "},
            files={"file": ("a.wav", _WAV_1S, "audio/wav")},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/clips",
            headers={"X-User-Id": str(u1)},
            data={"title": "Bad Name"},
            files={"file": ("   ", _WAV_1S, "audio/wav")},
        ).status_code
        == 422
    )

    # Empty file -> 400 UPLOAD_FAILED
    empty_resp = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u1)},
        data={"title": "Empty"},
        files={"file": ("empty.wav", b"", "audio/wav")},
    )
    assert empty_resp.status_code == 400
    assert empty_resp.json()["error"]["code"] == "UPLOAD_FAILED"

    # Unsupported format -> 415
    assert (
        client.post(
            "/api/clips",
            headers={"X-User-Id": str(u1)},
            data={"title": "Ogg"},
            files={"file": ("bad.ogg", _WAV_1S, "audio/ogg")},
        ).status_code
        == 415
    )

    # Over 60 seconds -> 422 DURATION_LIMIT
    over_resp = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u1)},
        data={"title": "Too Long"},
        files={"file": ("long.wav", _WAV_61S, "audio/wav")},
    )
    assert over_resp.status_code == 422
    assert over_resp.json()["error"]["code"] == "DURATION_LIMIT"

    # Exact 60 seconds -> 201
    ok_60 = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u1)},
        data={
            "title": "Exact Sixty",
            "description": "60s clip",
            "transcript": "tone",
        },
        files={"file": ("sixty.wav", _WAV_60S, "audio/wav")},
    )
    assert ok_60.status_code == 201
    c1 = ok_60.json()
    assert c1["ownerId"] == u1
    assert c1["title"] == "Exact Sixty"
    assert c1["description"] == "60s clip"
    assert c1["transcript"] == "tone"
    assert c1["durationSeconds"] == pytest.approx(60.0, abs=1e-6)
    assert ok_60.headers["location"] == f"/api/clips/{c1['id']}"

    # Second clip by u1 with blank optional fields normalized to None
    ok_2 = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u1)},
        data={"title": "Clip Two", "description": "  ", "transcript": ""},
        files={"file": ("two.wav", _WAV_1S, "audio/wav")},
    )
    assert ok_2.status_code == 201
    c2 = ok_2.json()
    assert c2["description"] is None
    assert c2["transcript"] is None

    # Clip by u2
    ok_3 = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u2)},
        data={"title": "Clip Three"},
        files={"file": ("three.wav", _WAV_1S, "audio/wav")},
    )
    assert ok_3.status_code == 201
    c3 = ok_3.json()

    # Retrieve single clip + audio stream
    assert client.get(f"/api/clips/{c1['id']}").json() == c1
    assert client.get("/api/clips/bad-id").status_code == 404
    assert client.get("/api/clips/clip-9999").status_code == 404

    audio_resp = client.get(c1["audioUrl"])
    assert audio_resp.status_code == 200
    assert audio_resp.content == _WAV_60S

    # Paginated list of all clips
    all_p1 = client.get("/api/clips", params={"page": 1, "pageSize": 2})
    assert all_p1.status_code == 200
    # 3 uploaded clips plus the seeded service clip (docs/backend-design.md §11).
    assert all_p1.json()["total"] == 4
    assert all_p1.json()["totalPages"] == 2
    assert [item["id"] for item in all_p1.json()["items"]] == [c3["id"], c2["id"]]

    # Invalid pagination -> 422
    assert client.get("/api/clips", params={"page": 0}).status_code == 422
    assert client.get("/api/clips", params={"pageSize": 101}).status_code == 422

    # Paginated list by specific user
    u1_clips = client.get(f"/api/users/{u1}/clips", params={"page": 1, "pageSize": 10})
    assert u1_clips.status_code == 200
    assert u1_clips.json()["total"] == 2
    assert [item["id"] for item in u1_clips.json()["items"]] == [c2["id"], c1["id"]]
    assert client.get("/api/users/999/clips").status_code == 404

    # Delete clip: auth required, owner-only, 404 on missing/malformed
    assert client.delete(f"/api/clips/{c1['id']}").status_code == 401
    assert (
        client.delete(f"/api/clips/{c1['id']}", headers={"X-User-Id": str(u2)}).status_code
        == 403
    )
    assert (
        client.delete("/api/clips/bad", headers={"X-User-Id": str(u1)}).status_code == 404
    )
    assert (
        client.delete("/api/clips/clip-9999", headers={"X-User-Id": str(u1)}).status_code
        == 404
    )
    assert (
        client.delete(f"/api/clips/{c1['id']}", headers={"X-User-Id": str(u1)}).status_code
        == 204
    )
    assert client.get(f"/api/clips/{c1['id']}").status_code == 404

    # Oversized upload via patched MAX_UPLOAD_BYTES -> 413
    monkeypatch.setattr(clips_api, "MAX_UPLOAD_BYTES", 100)
    too_big = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u1)},
        data={"title": "Too Big"},
        files={"file": ("big.wav", _WAV_1S, "audio/wav")},
    )
    assert too_big.status_code == 413
    assert too_big.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_comments_and_likes_lifecycle_and_ownership(client: TestClient) -> None:
    u1 = client.post("/api/users", json={"username": "u1"}).json()["id"]
    u2 = client.post("/api/users", json={"username": "u2"}).json()["id"]

    clip = client.post(
        "/api/clips",
        headers={"X-User-Id": str(u1)},
        data={"title": "Talk"},
        files={"file": ("talk.wav", _WAV_1S, "audio/wav")},
    ).json()
    clip_id = clip["id"]

    # Comments: auth, validation, missing clip/user
    assert (
        client.post(f"/api/clips/{clip_id}/comments", json={"text": "Hi"}).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/clips/{clip_id}/comments",
            headers={"X-User-Id": str(u1)},
            json={"text": "   "},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/clips/clip-9999/comments",
            headers={"X-User-Id": str(u1)},
            json={"text": "Hi"},
        ).status_code
        == 404
    )
    assert client.get("/api/clips/bad/comments").status_code == 404
    assert client.get("/api/clips/clip-9999/comments").status_code == 404
    assert client.get("/api/users/999/comments").status_code == 404

    cm1 = client.post(
        f"/api/clips/{clip_id}/comments",
        headers={"X-User-Id": str(u1)},
        json={"text": "First!"},
    )
    assert cm1.status_code == 201
    cm2 = client.post(
        f"/api/clips/{clip_id}/comments",
        headers={"X-User-Id": str(u2)},
        json={"text": "Nice clip"},
    )
    assert cm2.status_code == 201

    clip_comments = client.get(
        f"/api/clips/{clip_id}/comments", params={"page": 1, "pageSize": 1}
    )
    assert clip_comments.status_code == 200
    assert clip_comments.json()["total"] == 2
    assert clip_comments.json()["totalPages"] == 2
    assert clip_comments.json()["items"][0]["text"] == "Nice clip"

    u2_comments = client.get(f"/api/users/{u2}/comments")
    assert u2_comments.status_code == 200
    assert u2_comments.json()["total"] == 1
    assert u2_comments.json()["items"][0]["id"] == cm2.json()["id"]

    # Delete comment: owner-only
    c2_id = cm2.json()["id"]
    assert client.delete(f"/api/comments/{c2_id}").status_code == 401
    assert (
        client.delete(f"/api/comments/{c2_id}", headers={"X-User-Id": str(u1)}).status_code
        == 403
    )
    assert (
        client.delete("/api/comments/99999", headers={"X-User-Id": str(u1)}).status_code
        == 404
    )
    assert (
        client.delete(f"/api/comments/{c2_id}", headers={"X-User-Id": str(u2)}).status_code
        == 204
    )
    assert client.get(f"/api/clips/{clip_id}/comments").json()["total"] == 1

    # Likes: the caller's like is an idempotent sub-resource (PUT ensures, DELETE ensures not).
    likes_url = f"/api/clips/{clip_id}/likes"
    for method in (client.put, client.delete):
        assert method(likes_url).status_code == 401
        assert method(likes_url, headers={"X-User-Id": "not-an-id"}).status_code == 401
        assert (
            method(
                likes_url,
                headers={"X-User-Id": config.get_ephemeral_user_id()},
            ).status_code
            == 401
        ), "INV-L1: an ephemeral viewer can never own a stored like"
        assert (
            method(
                likes_url,
                headers={"X-User-Id": "00000000-0000-7000-8000-0000000000aa"},
            ).status_code
            == 401
        )

    for method in (client.put, client.delete):
        missing = method("/api/clips/clip-9999/likes", headers={"X-User-Id": str(u1)})
        assert missing.status_code == 404
        assert missing.json()["error"]["code"] == "CLIP_NOT_FOUND"

    # The old create-like verb is gone.
    assert (
        client.post(likes_url, headers={"X-User-Id": str(u1)}).status_code == 405
    )

    assert client.get("/api/clips/clip-9999/likes").status_code == 404
    assert client.get("/api/users/999/likes").status_code == 404

    # PUT creates the like (201) and returns the committed state.
    lk1 = client.put(likes_url, headers={"X-User-Id": str(u1)})
    assert lk1.status_code == 201
    assert lk1.json() == {"likedByMe": True, "likeCount": 1}

    # Repeating PUT is a no-op (200), not a conflict, and cannot duplicate the row.
    lk1_again = client.put(likes_url, headers={"X-User-Id": str(u1)})
    assert lk1_again.status_code == 200
    assert lk1_again.json() == {"likedByMe": True, "likeCount": 1}
    assert client.get(likes_url).json()["total"] == 1

    lk2 = client.put(likes_url, headers={"X-User-Id": str(u2)})
    assert lk2.status_code == 201
    assert lk2.json() == {"likedByMe": True, "likeCount": 2}

    u1_likes = client.get(f"/api/users/{u1}/likes")
    assert u1_likes.status_code == 200
    assert u1_likes.json()["total"] == 1
    u1_like_id = u1_likes.json()["items"][0]["id"]

    clip_likes = client.get(likes_url, params={"page": 1, "pageSize": 1})
    assert clip_likes.status_code == 200
    assert clip_likes.json()["total"] == 2
    assert clip_likes.json()["totalPages"] == 2

    # DELETE removes u1's like (200) and returns the resulting state; repeating it is a no-op.
    unliked = client.delete(likes_url, headers={"X-User-Id": str(u1)})
    assert unliked.status_code == 200
    assert unliked.json() == {"likedByMe": False, "likeCount": 1}
    unliked_again = client.delete(likes_url, headers={"X-User-Id": str(u1)})
    assert unliked_again.status_code == 200
    assert unliked_again.json() == {"likedByMe": False, "likeCount": 1}
    assert client.get(likes_url).json()["total"] == 1
    u2_likes = client.get(f"/api/users/{u2}/likes")
    assert u2_likes.json()["total"] == 1, "u1 unliking must not touch u2's like"
    u2_like_id = u2_likes.json()["items"][0]["id"]

    # Liking again after an unlike creates a fresh row.
    reliked = client.put(likes_url, headers={"X-User-Id": str(u1)})
    assert reliked.status_code == 201
    assert reliked.json() == {"likedByMe": True, "likeCount": 2}
    relike_ids = [
        like["id"] for like in client.get(f"/api/users/{u1}/likes").json()["items"]
    ]
    assert len(relike_ids) == 1
    assert relike_ids[0] != u1_like_id

    # Delete like by ID stays owner-only and non-idempotent.
    assert client.delete(f"/api/likes/{u2_like_id}").status_code == 401
    assert (
        client.delete(f"/api/likes/{u2_like_id}", headers={"X-User-Id": str(u1)}).status_code
        == 403
    )
    assert (
        client.delete("/api/likes/99999", headers={"X-User-Id": str(u1)}).status_code == 404
    )
    assert (
        client.delete(f"/api/likes/{u2_like_id}", headers={"X-User-Id": str(u2)}).status_code
        == 204
    )
    assert client.get(likes_url).json()["total"] == 1

    # DELETE on the sub-resource drains the last like and stays 200.
    assert client.delete(likes_url, headers={"X-User-Id": str(u1)}).json() == {
        "likedByMe": False,
        "likeCount": 0,
    }
    assert client.delete(likes_url, headers={"X-User-Id": str(u1)}).json() == {
        "likedByMe": False,
        "likeCount": 0,
    }
