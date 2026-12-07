"""Targeted unit and DB tests killing triaged backend mutation survivors (6c)."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import audio_validation, db  # noqa: E402
from app.api import recordings as recordings_api  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.main import create_app  # noqa: E402


def test_validate_upload_declared_format_uses_last_dot() -> None:
    """Multi-dot upload filenames resolve extension from the final dot (rfind)."""
    fmt, mime = audio_validation.validate_upload_declared_format(
        "my.track.v2.wav",
        "audio/wav",
    )
    assert fmt == "wav"
    assert mime == "audio/wav"


def test_sanitize_filename_255_char_boundary() -> None:
    """Filenames of exact length 255 are accepted while 256-char names are rejected."""
    max_name = ("a" * 251) + ".wav"
    assert len(max_name) == 255
    assert audio_validation.sanitize_filename(max_name) == max_name
    assert audio_validation.sanitize_filename("a" + max_name) is None


def test_check_decoders_available_rejects_when_only_ffmpeg_not_executable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Decoder check fails 503 when ffprobe is executable but ffmpeg is not."""
    monkeypatch.setattr(
        audio_validation.shutil,
        "which",
        lambda name: f"/usr/bin/{name}",
    )
    monkeypatch.setattr(
        audio_validation.os,
        "access",
        lambda path, _mode: path.endswith("ffprobe"),
    )
    with pytest.raises(ApiError) as exc_info:
        audio_validation.check_decoders_available()
    assert exc_info.value.code == "DECODER_UNAVAILABLE"
    assert exc_info.value.status_code == 503


def test_parse_recording_declared_mime_normalizes_aliases() -> None:
    """Recording declared MIME aliases normalize to canonical MIME strings."""
    assert audio_validation.parse_recording_declared_mime("audio/x-wav") == "audio/wav"
    assert audio_validation.parse_recording_declared_mime("audio/mp3") == "audio/mpeg"
    assert (
        audio_validation.parse_recording_declared_mime("audio/x-m4a; codecs=mp4a")
        == "audio/mp4"
    )


def test_replace_clip_sha256_mismatch_raises_500_storage_failed(tmp_path: Path) -> None:
    """Mismatched expected_sha256 raises 500 STORAGE_FAILED before DB write."""
    db_path = tmp_path / "sha_mismatch.db"
    db.init_db(db_path)

    with pytest.raises(ApiError) as exc_info:
        db.replace_clip(
            db_path,
            source="upload",
            mime_type="audio/wav",
            original_filename="tone.wav",
            duration_seconds=1.0,
            audio=b"WAVDATA",
            expected_sha256="0" * 64,
        )
    assert exc_info.value.code == "STORAGE_FAILED"
    assert exc_info.value.status_code == 500


def test_http_exception_500_maps_to_internal_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Starlette/FastAPI HTTPException(500) maps to INTERNAL_ERROR, not VALIDATION_ERROR."""
    db_path = tmp_path / "http500.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app = create_app()

    @app.get("/_test/http-500")
    def _raise_500() -> None:
        raise HTTPException(status_code=500, detail="boom")

    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get("/_test/http-500")
    assert resp.status_code == 500
    assert resp.json()["error"]["code"] == "INTERNAL_ERROR"


def test_upload_missing_filename_reports_query_field_detail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing fileName query parameter returns structured query field error entry."""
    db_path = tmp_path / "missing_fn.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app = create_app()

    with TestClient(app) as client:
        resp = client.post(
            "/api/uploads",
            params={"ownershipConfirmed": "true"},
            headers={"Content-Type": "audio/wav"},
            content=b"WAVDATA",
        )
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    fields = body["error"]["details"]["fields"]
    assert fields == [
        {
            "loc": ["query", "fileName"],
            "msg": "Field required",
            "type": "missing",
        }
    ]


def test_recording_content_length_exceeding_limit_returns_413() -> None:
    """Recording bounded body reader returns 413 FILE_TOO_LARGE when Content-Length > limit."""
    async def receive() -> dict[str, object]:
        return {"type": "http.request", "body": b"", "more_body": False}

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/recordings",
        "headers": [(b"content-length", b"100")],
    }
    req = Request(scope, receive)
    with pytest.raises(ApiError) as exc_info:
        asyncio.run(recordings_api._read_bounded_body(req, limit_bytes=64))
    assert exc_info.value.code == "FILE_TOO_LARGE"
    assert exc_info.value.status_code == 413
    assert exc_info.value.details == {"limitBytes": 64}
