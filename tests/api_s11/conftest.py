"""Shared fixtures for the S-11 (AC-11.x) API acceptance tests.

Derived from docs/design/S-11.md §9 and docs/design/S-11-api-contract-proposal.md, not from the
implementation. These tests never load a real Whisper model: they run with
YAPPIFY_TRANSCRIPTION_ENGINE=fake (allowed only with YAPPIFY_TEST_MODE=1) or with the engine off.

The fake engine is scripted through the test-mode route POST /api/test/transcription-script with
{"outcomes": [...]}, consumed one per transcription job in order. Each outcome may contain
"text", "noSpeech", "language", "languageProbability", "failWith" (a transcription error code) and
"delaySeconds". With no scripted outcome, the fake engine reports no speech for silent audio and a
fixed English text otherwise.
"""

from __future__ import annotations

import io
import math
import sqlite3
import struct
import sys
import time
import wave
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import MOCK_USER_ID  # noqa: E402
from app.seed import SERVICE_USERNAME  # noqa: E402

FAKE_ENV = {"YAPPIFY_TEST_MODE": "1", "YAPPIFY_TRANSCRIPTION_ENGINE": "fake"}
TERMINAL = {"completed", "failed"}
TRANSCRIPTION_KEYS = {
    "clipId", "status", "text", "noSpeech", "language", "languageProbability",
    "model", "error", "attempts", "updatedAt", "completedAt",
}


def make_wav(seconds: float, *, silent: bool = False, freq: float = 440.0, rate: int = 16_000) -> bytes:
    """Build a 16-bit mono PCM WAV with the standard library (a tone, or digital silence)."""
    frames = int(seconds * rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        if silent:
            w.writeframes(b"\x00\x00" * frames)
        else:
            w.writeframes(
                b"".join(
                    struct.pack("<h", int(12_000 * math.sin(2 * math.pi * freq * i / rate)))
                    for i in range(frames)
                )
            )
    return buf.getvalue()


@pytest.fixture(scope="session")
def speech_wav() -> bytes:
    return make_wav(3.0)


@pytest.fixture(scope="session")
def other_wav() -> bytes:
    return make_wav(2.0, freq=660.0)


@pytest.fixture(scope="session")
def silent_wav() -> bytes:
    return make_wav(3.0, silent=True)


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return (tmp_path / "s11.db").resolve()


@pytest.fixture()
def make_client(db_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[..., Any]]:
    """Return a factory creating a started TestClient (lifespan entered) for db_path and env."""
    from fastapi.testclient import TestClient

    stack = ExitStack()

    def _factory(env: dict[str, str] | None = None, *, path: Path | None = None) -> Any:
        for key in (
            "YAPPIFY_TEST_MODE",
            "YAPPIFY_TRANSCRIPTION_ENGINE",
            "YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS",
        ):
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("YAPPIFY_DB_PATH", str(path or db_path))
        for key, value in (env or {}).items():
            monkeypatch.setenv(key, value)
        from app.main import create_app

        return stack.enter_context(TestClient(create_app()))

    yield _factory
    stack.close()


def upload(client: Any, data: bytes, name: str = "speech.wav") -> dict[str, Any]:
    resp = client.post(
        "/api/uploads",
        params={"fileName": name, "ownershipConfirmed": "true"},
        content=data,
        headers={"Content-Type": "audio/wav"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def record(client: Any, data: bytes) -> dict[str, Any]:
    resp = client.post("/api/recordings", content=data, headers={"Content-Type": "audio/wav"})
    assert resp.status_code == 201, resp.text
    return resp.json()


def publish(client: Any, data: bytes, *, user_id: str = MOCK_USER_ID, title: str = "S-11 clip") -> dict[str, Any]:
    resp = client.post(
        "/api/clips",
        headers={"X-User-Id": str(user_id)},
        data={"title": title, "transcript": "Creator typed this."},
        files={"file": ("speech.wav", data, "audio/wav")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def script(client: Any, *outcomes: dict[str, Any]) -> None:
    resp = client.post("/api/test/transcription-script", json={"outcomes": list(outcomes)})
    assert resp.status_code == 204, resp.text


def get_transcription(client: Any, clip_id: str, *, user_id: str | None = None) -> Any:
    headers = {"X-User-Id": str(user_id)} if user_id is not None else {}
    return client.get(f"/api/clips/{clip_id}/transcription", headers=headers)


def wait_for(
    client: Any,
    clip_id: str,
    statuses: set[str] = TERMINAL,
    *,
    timeout: float = 20.0,
    user_id: str | None = None,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last: Any = None
    while time.monotonic() < deadline:
        resp = get_transcription(client, clip_id, user_id=user_id)
        assert resp.status_code == 200, resp.text
        last = resp.json()
        if last["status"] in statuses:
            return last
        time.sleep(0.05)
    raise AssertionError(f"transcription of {clip_id} never reached {statuses}; last={last}")


def assert_transcription_shape(body: dict[str, Any], clip_id: str) -> None:
    assert set(body) == TRANSCRIPTION_KEYS
    assert body["clipId"] == clip_id
    assert isinstance(body["attempts"], int) and body["attempts"] >= 0
    if body["status"] == "completed":
        assert isinstance(body["text"], str)
        assert body["completedAt"] is not None
        assert body["error"] is None
    if body["status"] == "failed":
        assert set(body["error"]) == {"code", "message"}
        assert body["error"]["message"]
    if body["noSpeech"]:
        assert body["text"] == "" and body["language"] is None


def assert_error(resp: Any, status: int, code: str) -> None:
    assert resp.status_code == status, resp.text
    body = resp.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert body["error"]["message"]


def numeric(clip_id: str) -> int:
    return int(clip_id.split("-", 1)[1])


FIXTURE_CLIP_IDS_SQL = (
    "SELECT c.id FROM clips c JOIN users u ON u.id = c.owner_id WHERE u.username = ?"
)


def transcription_rows(db: Path) -> list[tuple[Any, ...]]:
    """Rows belonging to the clips under test.

    The seeded `yappify` demo fixture always carries a completed no-speech row, so it is excluded
    here rather than in every assertion: these tests are about what the worker does to their own
    clips.
    """
    with sqlite3.connect(db) as conn:
        return conn.execute(
            "SELECT clip_id, status FROM transcriptions "
            f"WHERE clip_id NOT IN ({FIXTURE_CLIP_IDS_SQL}) ORDER BY clip_id",
            (SERVICE_USERNAME,),
        ).fetchall()
