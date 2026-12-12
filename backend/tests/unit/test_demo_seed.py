"""Seeded service account and its demo clip (docs/backend-design.md §11)."""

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

from app import seed  # noqa: E402
from app.config import MOCK_USER_ID  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def seeded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, Path]:
    db_path = tmp_path / "seeded.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app = create_app()
    with TestClient(app) as client:
        yield client, db_path


def _make_wav(seconds: float = 1.0, sample_rate: int = 8_000) -> bytes:
    num_samples = round(seconds * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        frames = bytearray(num_samples * 2)
        for index in range(num_samples):
            struct.pack_into(
                "<h",
                frames,
                index * 2,
                int(8_000 * math.sin(2.0 * math.pi * 440.0 * index / sample_rate)),
            )
        writer.writeframesraw(bytes(frames))
    return buf.getvalue()


def _find_demo_clip(client: TestClient) -> dict[str, object]:
    listing = client.get("/api/clips", params={"pageSize": 100}).json()
    return next(
        item for item in listing["items"] if item["title"] == seed.DEMO_CLIP_TITLE
    )


def test_demo_clip_is_a_normal_published_clip(seeded: tuple[TestClient, Path]) -> None:
    client, _ = seeded
    demo = _find_demo_clip(client)

    # Same shape as any uploaded clip: no demo-only field, no separate endpoint.
    uploaded = client.post(
        "/api/clips",
        headers={"X-User-Id": MOCK_USER_ID},
        data={"title": "Reference upload"},
        files={"file": ("ref.wav", _make_wav(), "audio/wav")},
    ).json()
    assert set(demo) == set(uploaded)
    assert demo["mimeType"] == seed.DEMO_CLIP_MIME
    assert demo["durationSeconds"] == pytest.approx(1.1, abs=0.01)
    assert demo["audioUrl"] == f"/api/clips/{demo['id']}/audio"

    author = next(
        user
        for user in client.get("/api/users", params={"pageSize": 100}).json()["items"]
        if user["id"] == demo["ownerId"]
    )
    assert author["username"] == seed.SERVICE_USERNAME
    assert author["displayName"] == seed.SERVICE_DISPLAY_NAME

    likes = client.get(f"/api/clips/{demo['id']}/likes").json()
    assert likes["total"] >= 1, "the seeded clip must arrive with at least one like"

    audio = client.get(str(demo["audioUrl"]))
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/wav")
    assert len(audio.content) == demo["byteSize"]


def test_demo_clip_ships_as_no_speech_and_is_never_queued(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fixture has no speech, so it ships completed with empty text, not a pending job."""
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "speechless.db"))
    monkeypatch.setenv("YAPPIFY_TRANSCRIPTION_ENGINE", "fake")
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    with TestClient(create_app()) as client:
        demo = _find_demo_clip(client)
        body = client.get(f"/api/clips/{demo['id']}/transcription").json()

        assert body["status"] == "completed"
        assert body["text"] == ""
        assert body["noSpeech"] is True
        assert body["language"] is None
        # backfill must skip it: a seeded fixture should never reach the engine.
        assert body["attempts"] == 1


def test_seeding_is_idempotent(seeded: tuple[TestClient, Path]) -> None:
    client, db_path = seeded
    seed.ensure_demo_content(db_path)
    seed.ensure_demo_content(db_path)

    clip_ids = [
        item["id"]
        for item in client.get("/api/clips", params={"pageSize": 100}).json()["items"]
        if item["title"] == seed.DEMO_CLIP_TITLE
    ]
    assert len(clip_ids) == 1

    usernames = [
        user["username"]
        for user in client.get("/api/users", params={"pageSize": 100}).json()["items"]
        if user["username"] == seed.SERVICE_USERNAME
    ]
    assert len(usernames) == 1

    likes = client.get(f"/api/clips/{clip_ids[0]}/likes").json()
    assert likes["total"] == 1, "re-seeding must not duplicate the demo like"

    transcription = client.get(f"/api/clips/{clip_ids[0]}/transcription").json()
    assert transcription["status"] == "completed"
    assert transcription["noSpeech"] is True


def test_reset_restores_the_demo_clip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The demo clip is a fixture: /api/test/reset clears user data but keeps it."""
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "reset.db"))
    monkeypatch.setenv("YAPPIFY_TEST_MODE", "1")
    with TestClient(create_app()) as client:
        created = client.post(
            "/api/users", json={"username": "reset_viewer"}
        ).json()
        uploaded = client.post(
            "/api/clips",
            headers={"X-User-Id": str(created["id"])},
            data={"title": "Gone after reset"},
            files={"file": ("gone.wav", _make_wav(), "audio/wav")},
        )
        assert uploaded.status_code == 201

        assert client.post("/api/test/reset").status_code == 204

        titles = [
            item["title"]
            for item in client.get("/api/clips", params={"pageSize": 100}).json()["items"]
        ]
        assert titles == [seed.DEMO_CLIP_TITLE]

        demo = _find_demo_clip(client)
        assert client.get(f"/api/clips/{demo['id']}/likes").json()["total"] == 1
