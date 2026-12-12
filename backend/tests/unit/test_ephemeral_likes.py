"""Ephemeral like identity (INV-L1) and bulk like import."""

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

from app import config, db  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.main import create_app  # noqa: E402


def _make_wav(seconds: float = 1.0, sample_rate: int = 8_000) -> bytes:
    num_samples = round(seconds * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        period = min(sample_rate, num_samples)
        one_sec = bytearray(period * 2)
        for i in range(period):
            value = int(8_000 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
            struct.pack_into("<h", one_sec, i * 2, value)
        full, rem = divmod(num_samples, period)
        wf.writeframesraw(bytes(one_sec) * full + bytes(one_sec[: rem * 2]))
    return buf.getvalue()


_WAV_1S = _make_wav()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "ephemeral_likes.db"))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    monkeypatch.delenv("YAPPIFY_EPHEMERAL_USER_ID", raising=False)
    with TestClient(create_app()) as tc:
        yield tc


def _new_user(client: TestClient, username: str) -> str:
    return str(client.post("/api/users", json={"username": username}).json()["id"])


def _publish(client: TestClient, owner_id: str, title: str) -> str:
    response = client.post(
        "/api/clips",
        headers={"X-User-Id": str(owner_id)},
        data={"title": title},
        files={"file": ("tone.wav", _WAV_1S, "audio/wav")},
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def test_ephemeral_user_id_defaults_to_the_nil_uuid_and_accepts_only_uuids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(config.EPHEMERAL_USER_ID_ENV, raising=False)
    assert config.get_ephemeral_user_id() == config.DEFAULT_EPHEMERAL_USER_ID
    assert config.get_ephemeral_user_id() == config.EPHEMERAL_USER_ID

    monkeypatch.setenv(config.EPHEMERAL_USER_ID_ENV, "00000000-0000-7000-8000-0000000000ff")
    assert config.get_ephemeral_user_id() == "00000000-0000-7000-8000-0000000000ff"

    for bad in ("9", "-7", "not-a-uuid"):
        monkeypatch.setenv(config.EPHEMERAL_USER_ID_ENV, bad)
        with pytest.raises(RuntimeError):
            config.get_ephemeral_user_id()


def test_ensure_like_refuses_the_ephemeral_owner(client: TestClient) -> None:
    owner_id = _new_user(client, "range_owner")
    clip_id = _publish(client, owner_id, "Ephemeral target")
    numeric_clip_id = db.parse_clip_id(clip_id)
    assert numeric_clip_id is not None

    with pytest.raises(ApiError) as error:
        db.ensure_like(
            client.app.state.db_path,
            user_id=config.get_ephemeral_user_id(),
            clip_id=numeric_clip_id,
        )
    assert error.value.code == "FORBIDDEN"
    assert error.value.status_code == 403

    likes = client.get(f"/api/clips/{clip_id}/likes").json()
    assert likes["total"] == 0, "INV-L1: the backend must never store an ephemeral like"


def test_like_import_is_idempotent_dedupes_and_skips_unknown_clips(client: TestClient) -> None:
    owner_id = _new_user(client, "import_owner")
    listener_id = _new_user(client, "import_listener")
    first_clip = _publish(client, owner_id, "First")
    second_clip = _publish(client, owner_id, "Second")

    payload = {"clipIds": [first_clip, second_clip, first_clip, "clip-99999"]}
    first = client.post("/api/likes/import", headers={"X-User-Id": str(listener_id)}, json=payload)
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["imported"] == 2
    assert body["skipped"] == 1, "only the unknown clip is skipped; duplicates are de-duplicated"
    assert {like["clipId"] for like in body["likes"]} == {first_clip, second_clip}
    assert all(like["userId"] == listener_id for like in body["likes"])

    second = client.post("/api/likes/import", headers={"X-User-Id": str(listener_id)}, json=payload)
    assert second.status_code == 200, second.text
    assert second.json()["imported"] == 0
    assert second.json()["skipped"] == 3
    assert second.json()["likes"] == []

    assert client.get(f"/api/clips/{first_clip}/likes").json()["total"] == 1
    assert client.get(f"/api/clips/{second_clip}/likes").json()["total"] == 1


def test_like_import_requires_auth_and_rejects_malformed_clip_ids(client: TestClient) -> None:
    listener_id = _new_user(client, "import_guard")

    divided = client.post("/api/likes/import", json={"clipIds": ["clip-1"]})
    assert divided.status_code == 401

    malformed = client.post(
        "/api/likes/import",
        headers={"X-User-Id": str(listener_id)},
        json={"clipIds": ["not-a-clip"]},
    )
    assert malformed.status_code == 422

    empty = client.post(
        "/api/likes/import",
        headers={"X-User-Id": str(listener_id)},
        json={"clipIds": []},
    )
    assert empty.status_code == 422

    ephemeral_header = client.post(
        "/api/likes/import",
        headers={"X-User-Id": str(config.get_ephemeral_user_id())},
        json={"clipIds": ["clip-1"]},
    )
    assert ephemeral_header.status_code == 401, "the header parser rejects any id below 1"
