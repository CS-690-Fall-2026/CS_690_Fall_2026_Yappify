"""Unit and integration coverage tests for backend API endpoints E1-E8 and streaming limits."""

from __future__ import annotations

import io
import math
import struct
import sys
import wave
from contextlib import closing
from pathlib import Path
from typing import AsyncIterator, Iterator

import pytest
from fastapi.testclient import TestClient
from starlette.requests import ClientDisconnect, Request

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db  # noqa: E402
from app.api import recordings as recordings_api  # noqa: E402
from app.api import uploads as uploads_api  # noqa: E402
from app.config import MAX_UPLOAD_BYTES, MOCK_USER_ID  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.main import create_app  # noqa: E402


def _make_wav_bytes(duration_seconds: float = 1.0, sample_rate: int = 8_000) -> bytes:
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


def _make_fake_request(
    *,
    headers: dict[str, str] | None = None,
    chunks: list[bytes] | None = None,
    disconnect: bool = False,
) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1"))
        for k, v in (headers or {}).items()
    ]
    pending = list(chunks or [])

    async def receive() -> dict[str, object]:
        if disconnect:
            return {"type": "http.disconnect"}
        if pending:
            chunk = pending.pop(0)
            return {"type": "http.request", "body": chunk, "more_body": bool(pending)}
        return {"type": "http.request", "body": b"", "more_body": False}

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/uploads",
        "headers": raw_headers,
    }
    return Request(scope, receive)


def test_system_endpoints_e1_e2_and_test_reset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """E1 health, E2 current user, and POST /api/test/reset handle happy and failure paths."""
    db_path = tmp_path / "sys.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.setenv("YAPPIFY_TEST_MODE", "1")
    app = create_app()

    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/api/users/me").json() == {
            "id": MOCK_USER_ID,
            "displayName": "Demo User",
        }

        # Seed a clip, then verify /api/test/reset clears clips
        db.replace_clip(
            db_path,
            source="upload",
            mime_type="audio/wav",
            original_filename="tone.wav",
            duration_seconds=1.0,
            audio=b"WAVDATA",
        )
        assert client.get("/api/uploads/current").status_code == 200
        assert client.post("/api/test/reset").status_code == 204
        assert client.get("/api/uploads/current").status_code == 404

        # Missing user row causes E1 health and E2 users/me to return 500 STORAGE_FAILED
        with closing(db.connect(db_path)) as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (MOCK_USER_ID,))
        r_health_err = client.get("/api/health")
        assert r_health_err.status_code == 500
        assert r_health_err.json()["error"]["code"] == "STORAGE_FAILED"

        r_user_err = client.get("/api/users/me")
        assert r_user_err.status_code == 500
        assert r_user_err.json()["error"]["code"] == "STORAGE_FAILED"

        # Reset re-seeds user-1
        assert client.post("/api/test/reset").status_code == 204
        assert client.get("/api/users/me").status_code == 200

        # Missing decoders causes E1 health -> 503 DECODER_UNAVAILABLE
        empty_bin = tmp_path / "no_decoders"
        empty_bin.mkdir()
        monkeypatch.setenv("PATH", str(empty_bin))
        r_503 = client.get("/api/health")
        assert r_503.status_code == 503
        assert r_503.json()["error"]["code"] == "DECODER_UNAVAILABLE"


def test_clips_e8_audio_delivery_404_200_and_206_and_500_corruption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """E8 serves exact bytes with Cache-Control: no-store, 404 on bad/missing IDs, 500 on corruption."""
    db_path = tmp_path / "clips.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app = create_app()

    wav_bytes = _make_wav_bytes(1.0)

    with TestClient(app) as client:
        for bad_id in ("abc", "clip-0", "clip-01", "123", "clip-99999999999999999999"):
            r_bad = client.get(f"/api/clips/{bad_id}/audio")
            assert r_bad.status_code == 404
            assert r_bad.json()["error"]["code"] == "CLIP_NOT_FOUND"

        r_missing = client.get("/api/clips/clip-9999/audio")
        assert r_missing.status_code == 404
        assert r_missing.json()["error"]["code"] == "CLIP_NOT_FOUND"

        up = client.post(
            "/api/uploads",
            params={"fileName": "sample.wav", "ownershipConfirmed": "true"},
            content=wav_bytes,
            headers={"Content-Type": "audio/wav"},
        )
        assert up.status_code == 201
        clip_id = up.json()["id"]
        audio_url = up.json()["audioUrl"]

        # No Range header: the complete body with 200 and exact metadata.
        r_audio = client.get(audio_url)
        assert r_audio.status_code == 200
        assert r_audio.content == wav_bytes
        assert r_audio.headers["content-type"] == "audio/wav"
        assert r_audio.headers["content-length"] == str(len(wav_bytes))
        assert r_audio.headers["cache-control"] == "no-store"
        assert r_audio.headers["accept-ranges"] == "bytes"

        # Single satisfiable Range: 206 with exactly the requested bytes.
        r_range = client.get(audio_url, headers={"Range": "bytes=0-10"})
        assert r_range.status_code == 206
        assert r_range.content == wav_bytes[:11]
        assert r_range.headers["content-range"] == f"bytes 0-10/{len(wav_bytes)}"
        assert r_range.headers["content-type"] == "audio/wav"
        assert r_range.headers["cache-control"] == "no-store"

        # Tamper stored hash -> 500 STORAGE_FAILED
        numeric_id = int(clip_id.split("-", 1)[1])
        with closing(db.connect(db_path)) as conn:
            conn.execute(
                "UPDATE clips SET sha256 = ? WHERE id = ?",
                ("0" * 64, numeric_id),
            )
        r_corrupt = client.get(audio_url)
        assert r_corrupt.status_code == 500
        assert r_corrupt.json()["error"]["code"] == "STORAGE_FAILED"


def test_uploads_vr01_step0_query_validation_and_get_delete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """E3 VR-01 step 0 validates fileName and ownershipConfirmed strictly; E4/E5 handle empty/present."""
    db_path = tmp_path / "uploads_q.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    app = create_app()

    with TestClient(app) as client:
        assert client.get("/api/uploads/current").status_code == 404
        assert client.delete("/api/uploads/current").status_code == 204

        invalid_queries: list[dict[str, str]] = [
            {},
            {"ownershipConfirmed": "true"},
            {"fileName": "", "ownershipConfirmed": "true"},
            {"fileName": "a" * 256, "ownershipConfirmed": "true"},
            {"fileName": "   ", "ownershipConfirmed": "true"},
            {"fileName": "..", "ownershipConfirmed": "true"},
            {"fileName": "dir/", "ownershipConfirmed": "true"},
            {"fileName": "tone.wav"},
            {"fileName": "tone.wav", "ownershipConfirmed": "maybe"},
        ]
        for params in invalid_queries:
            resp = client.post("/api/uploads", params=params, content=b"")
            assert resp.status_code == 422
            body = resp.json()
            assert body["error"]["code"] == "VALIDATION_ERROR"
            assert body["error"]["details"]["fields"]

        # Valid false boolean spellings hit step 1 OWNERSHIP_NOT_CONFIRMED
        for false_val in ("false", "0", "no", "off", "f", "n"):
            resp = client.post(
                "/api/uploads",
                params={"fileName": "tone.wav", "ownershipConfirmed": false_val},
                content=b"",
            )
            assert resp.status_code == 422
            assert resp.json()["error"]["code"] == "OWNERSHIP_NOT_CONFIRMED"


def test_streaming_size_limit_and_upload_recording_body_edges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """E3 and E6 reject oversized Content-Length, oversized streams without Content-Length, and disconnects."""
    db_path = tmp_path / "stream.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    app = create_app()

    with TestClient(app) as client:
        # E7 current recording starts 404
        assert client.get("/api/recordings/current").status_code == 404

        # Streaming upload > MAX_UPLOAD_BYTES without Content-Length triggers chunk limit (line 121)
        def _upload_chunks() -> Iterator[bytes]:
            chunk = b"\x00" * (1024 * 1024)
            for _ in range(20):
                yield chunk
            yield b"\x00"

        r_stream_up = client.post(
            "/api/uploads",
            params={"fileName": "big.wav", "ownershipConfirmed": "true"},
            content=_upload_chunks(),
            headers={"Content-Type": "audio/wav"},
        )
        assert r_stream_up.status_code == 413
        assert r_stream_up.json()["error"] == {
            "code": "FILE_TOO_LARGE",
            "message": "Audio files must be 20 MB or smaller.",
            "details": {"limitBytes": MAX_UPLOAD_BYTES},
        }

        # Streaming recording > patched limit without Content-Length triggers chunk limit (line 40)
        monkeypatch.setattr(recordings_api, "MAX_RECORDING_BYTES", 1024)

        def _rec_chunks() -> Iterator[bytes]:
            yield b"\x00" * 600
            yield b"\x00" * 600

        r_stream_rec = client.post(
            "/api/recordings",
            content=_rec_chunks(),
            headers={"Content-Type": "audio/webm"},
        )
        assert r_stream_rec.status_code == 413
        assert r_stream_rec.json()["error"]["code"] == "FILE_TOO_LARGE"
        assert r_stream_rec.json()["error"]["details"] == {"limitBytes": 1024}


@pytest.mark.anyio
async def test_read_bounded_body_direct_headers_and_client_disconnect() -> None:
    """_read_bounded_body handles non-numeric Content-Length, Content-Length > limit, empty chunks, and ClientDisconnect."""
    assert uploads_api._parse_bool_query(None) == (False, False)

    # uploads._read_bounded_body
    req_bad_len = _make_fake_request(
        headers={"content-length": "not-an-int"},
        chunks=[b"", b"abc"],
    )
    assert await uploads_api._read_bounded_body(req_bad_len, limit_bytes=10) == b"abc"

    req_over_len = _make_fake_request(headers={"content-length": "11"})
    with pytest.raises(ApiError) as up_len_exc:
        await uploads_api._read_bounded_body(req_over_len, limit_bytes=10)
    assert up_len_exc.value.code == "FILE_TOO_LARGE"
    assert up_len_exc.value.status_code == 413

    req_disc = _make_fake_request(disconnect=True)

    async def _raise_disconnect() -> AsyncIterator[bytes]:
        raise ClientDisconnect()
        yield b""  # pragma: no cover

    req_disc.stream = _raise_disconnect  # type: ignore[method-assign]
    with pytest.raises(ApiError) as up_disc_exc:
        await uploads_api._read_bounded_body(req_disc, limit_bytes=10)
    assert up_disc_exc.value.code == "UPLOAD_FAILED"
    assert up_disc_exc.value.status_code == 400

    # recordings._read_bounded_body
    rec_bad_len = _make_fake_request(
        headers={"content-length": "invalid"},
        chunks=[b"", b"xyz"],
    )
    assert await recordings_api._read_bounded_body(rec_bad_len, limit_bytes=10) == b"xyz"

    rec_over_len = _make_fake_request(headers={"content-length": "11"})
    with pytest.raises(ApiError) as rec_len_exc:
        await recordings_api._read_bounded_body(rec_over_len, limit_bytes=10)
    assert rec_len_exc.value.code == "FILE_TOO_LARGE"

    rec_disc = _make_fake_request(disconnect=True)
    rec_disc.stream = _raise_disconnect  # type: ignore[method-assign]
    with pytest.raises(ApiError) as rec_disc_exc:
        await recordings_api._read_bounded_body(rec_disc, limit_bytes=10)
    assert rec_disc_exc.value.code == "UPLOAD_FAILED"
