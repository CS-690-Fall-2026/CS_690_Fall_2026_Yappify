"""E8 byte-range delivery: a single satisfiable Range returns 206, everything else 200."""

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


_WAV = _make_wav()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "ranges.db"))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    with TestClient(create_app()) as tc:
        yield tc


@pytest.fixture()
def audio_url(client: TestClient) -> str:
    user = client.post("/api/users", json={"username": "range_owner"}).json()
    published = client.post(
        "/api/clips",
        headers={"X-User-Id": str(user["id"])},
        data={"title": "Range target"},
        files={"file": ("tone.wav", _WAV, "audio/wav")},
    )
    assert published.status_code == 201, published.text
    return f"/api/clips/{published.json()['id']}/audio"


def test_full_body_without_a_range_header(client: TestClient, audio_url: str) -> None:
    response = client.get(audio_url)
    assert response.status_code == 200
    assert response.content == _WAV
    assert response.headers["content-length"] == str(len(_WAV))
    assert response.headers["accept-ranges"] == "bytes"
    assert response.headers["cache-control"] == "no-store"


def test_satisfiable_ranges_return_exactly_those_bytes(client: TestClient, audio_url: str) -> None:
    total = len(_WAV)

    partial = client.get(audio_url, headers={"Range": "bytes=0-15"})
    assert partial.status_code == 206
    assert partial.content == _WAV[:16]
    assert partial.headers["content-range"] == f"bytes 0-15/{total}"
    assert partial.headers["content-length"] == "16"

    suffix = client.get(audio_url, headers={"Range": "bytes=-4"})
    assert suffix.status_code == 206
    assert suffix.content == _WAV[-4:]
    assert suffix.headers["content-range"] == f"bytes {total - 4}-{total - 1}/{total}"

    open_ended = client.get(audio_url, headers={"Range": "bytes=10-"})
    assert open_ended.status_code == 206
    assert open_ended.content == _WAV[10:]

    clamped = client.get(audio_url, headers={"Range": f"bytes=0-{total + 500}"})
    assert clamped.status_code == 206
    assert clamped.content == _WAV
    assert clamped.headers["content-range"] == f"bytes 0-{total - 1}/{total}"


def test_unsatisfiable_and_malformed_ranges_fall_back_to_the_full_body(
    client: TestClient, audio_url: str
) -> None:
    total = len(_WAV)
    for header in (
        f"bytes={total}-",
        "bytes=nonsense",
        "bytes=0-1,4-5",
        "bytes=-0",
        "bytes=9-4",
        "items=0-3",
    ):
        response = client.get(audio_url, headers={"Range": header})
        assert response.status_code == 200, header
        assert response.content == _WAV, header
        assert response.headers["content-length"] == str(total), header
