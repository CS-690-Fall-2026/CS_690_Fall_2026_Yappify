"""Shared fixtures and black-box helpers for the S-1 (AC-1) and S-7 (AC-7) API suite.

Authoritative specs:
- docs/backend-design.md (§3, §4, §5, §6, §7, §8, §8a)
- docs/design/S-1.md (§5, §6, §8, §9 AC-1)
- docs/design/S-7.md (§5, §6, §8, §9 AC-7)
- frontend/src/audio/constants.ts & frontend/src/audio/upload.ts

Black-box test-fault conventions (when YAPPIFY_TEST_MODE=1):
- DB hash corruption / write failures / DB unavailability: manipulated directly via
  stdlib sqlite3 / file operations against YAPPIFY_DB_PATH (tmp_path / "test.db").
- Decoder unavailable (503 DECODER_UNAVAILABLE): PATH shadowing so ffmpeg/ffprobe are
  missing or non-executable.
- Decode timeout (422 DECODE_TIMEOUT): PATH shadowing with a sleeping ffmpeg shim, plus
  optional YAPPIFY_DECODE_TIMEOUT_SECONDS / YAPPIFY_PROBE_TIMEOUT_SECONDS env overrides.
- Injected STORAGE_FAILED / INTERNAL_ERROR across all endpoints:
  YAPPIFY_TEST_MODE=1 with HTTP header `X-Test-Fault: storage_failed` or
  `X-Test-Fault: internal_error` (plus corrupted SQLite DB for STORAGE_FAILED).
"""

from __future__ import annotations

import importlib
import math
import re
import sqlite3
import struct
import subprocess
import sys
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
# Contract v2 (docs/backend-design.md §11): users.id is a UUIDv7 string; the
# server-owned mock user is the fixed seed UUID (backend/app/config.py MOCK_USER_ID).
MOCK_USER_ID = "0193b7c1-0001-7000-8000-000000000001"

DEMO_DB_PATH = (BACKEND_DIR / "data" / "yappify.db").resolve()

# S-7 constants (frontend/src/audio/constants.ts) and S-1 limits (docs/backend-design.md §3-§4)
MAX_CLIP_DURATION_SECONDS = 60
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20,971,520 bytes
MAX_RECORDING_BYTES = 50 * 1024 * 1024  # 52,428,800 bytes (pending OQ-7)

# User-facing error messages (frontend/src/audio/upload.ts + docs/backend-design.md §5)
ERROR_MESSAGES: dict[str, str] = {
    "VALIDATION_ERROR": "The audio file could not be loaded. Please try again.",
    "OWNERSHIP_NOT_CONFIRMED": "Please confirm that you own this audio or have permission to upload it.",
    "UNSUPPORTED_FORMAT": "Unsupported audio format. Please select MP3, WAV, or M4A.",
    "FILE_TOO_LARGE": "Audio files must be 20 MB or smaller.",
    "UPLOAD_FAILED": "The audio file could not be loaded. Please try again.",
    "INVALID_AUDIO": "This audio file could not be played or is invalid.",
    "DURATION_LIMIT": "Audio clips must be 60 seconds or shorter.",
    "CLIP_NOT_FOUND": "The audio file could not be loaded. Please try again.",
    "STORAGE_FAILED": "The audio file could not be loaded. Please try again.",
    "DECODER_UNAVAILABLE": "The audio file could not be loaded. Please try again.",
    "INTERNAL_ERROR": "The audio file could not be loaded. Please try again.",
}

CLIP_ID_RE = re.compile(r"^clip-[1-9][0-9]*$")


def load_app() -> Any:
    """Load backend `app.main:app` (or `create_app()`), falling back to a bare FastAPI()."""
    backend_str = str(BACKEND_DIR)
    if BACKEND_DIR.is_dir() and backend_str not in sys.path:
        sys.path.insert(0, backend_str)

    try:
        app_module = importlib.import_module("app.main")
    except ModuleNotFoundError as exc:
        if exc.name not in {"app", "app.main"}:
            raise
        try:
            from fastapi import FastAPI
        except ImportError as fastapi_exc:
            raise RuntimeError(
                "Neither backend app.main nor fastapi is installed in this environment."
            ) from fastapi_exc
        return FastAPI()

    create_app = getattr(app_module, "create_app", None)
    if callable(create_app):
        return create_app()
    return app_module.app


def _make_test_client(app: Any) -> Any:
    try:
        from fastapi.testclient import TestClient
    except ImportError as exc:
        raise RuntimeError(
            "fastapi.testclient.TestClient requires fastapi and httpx to be installed."
        ) from exc
    return TestClient(app)


def _generate_pcm_wav_bytes(
    *,
    duration_seconds: float | None = None,
    num_samples: int | None = None,
    sample_rate: int = 48_000,
    freq_hz: float = 440.0,
) -> bytes:
    """Deterministically synthesize mono 16-bit PCM WAV bytes via Python stdlib `wave`."""
    if num_samples is None:
        assert duration_seconds is not None
        num_samples = round(duration_seconds * sample_rate)

    import io

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        if num_samples > 0:
            # Generate 1 second of sine wave and tile it for fast deterministic generation.
            period_samples = min(sample_rate, num_samples)
            one_sec = bytearray(period_samples * 2)
            for i in range(period_samples):
                sample = int(12_000 * math.sin(2.0 * math.pi * freq_hz * i / sample_rate))
                struct.pack_into("<h", one_sec, i * 2, sample)
            full_chunks, remainder = divmod(num_samples, period_samples)
            wf.writeframesraw(bytes(one_sec) * full_chunks + bytes(one_sec[: remainder * 2]))
        else:
            wf.writeframesraw(b"")
    return buf.getvalue()


def _run_ffmpeg(args: list[str]) -> None:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


@dataclass(frozen=True)
class AudioFixtures:
    """Deterministic valid, boundary, and invalid audio byte fixtures cached per session."""

    wav_5s: bytes
    wav_60_00s: bytes
    wav_60_04s: bytes
    wav_61s: bytes
    wav_exact_20mb: bytes
    wav_zero_samples: bytes
    mp3_5s: bytes
    mp3_misleading_header_61s: bytes
    mp3_mid_corrupt_62s: bytes
    m4a_5s: bytes
    m4a_no_audio_stream: bytes
    webm_5s: bytes
    webm_65s: bytes
    ogg_5s: bytes
    flac_5s: bytes
    corrupt_bytes: bytes


@pytest.fixture(scope="session")
def audio_fixtures(tmp_path_factory: pytest.TempPathFactory) -> AudioFixtures:
    """Generate and cache all deterministic audio fixtures once per test session."""
    d = tmp_path_factory.mktemp("audio_fixtures")

    wav_5s = _generate_pcm_wav_bytes(duration_seconds=5.0)
    wav_60_00s = _generate_pcm_wav_bytes(duration_seconds=60.0)
    wav_60_04s = _generate_pcm_wav_bytes(duration_seconds=60.04)
    wav_61s = _generate_pcm_wav_bytes(duration_seconds=61.0)
    wav_zero_samples = _generate_pcm_wav_bytes(num_samples=0)

    # Exact 20,971,520-byte PCM WAV: 44-byte header + 10,485,738 samples (192 kHz = ~54.61 s <= 60 s).
    exact_samples = (MAX_UPLOAD_BYTES - 44) // 2
    wav_exact_20mb = _generate_pcm_wav_bytes(num_samples=exact_samples, sample_rate=192_000)
    assert len(wav_exact_20mb) == MAX_UPLOAD_BYTES

    wav_5s_path = d / "5s.wav"
    wav_5s_path.write_bytes(wav_5s)

    mp3_5s_path = d / "5s.mp3"
    _run_ffmpeg(["-i", str(wav_5s_path), "-c:a", "libmp3lame", "-b:a", "64k", str(mp3_5s_path)])

    m4a_5s_path = d / "5s.m4a"
    _run_ffmpeg(["-i", str(wav_5s_path), "-c:a", "aac", "-b:a", "64k", "-f", "ipod", str(m4a_5s_path)])

    webm_5s_path = d / "5s.webm"
    _run_ffmpeg(["-i", str(wav_5s_path), "-c:a", "libopus", "-b:a", "24k", "-f", "webm", str(webm_5s_path)])

    ogg_5s_path = d / "5s.ogg"
    _run_ffmpeg(["-i", str(wav_5s_path), "-c:a", "libopus", "-b:a", "24k", "-f", "ogg", str(ogg_5s_path)])

    flac_5s_path = d / "5s.flac"
    _run_ffmpeg(["-i", str(wav_5s_path), "-c:a", "flac", "-f", "flac", str(flac_5s_path)])

    webm_65s_path = d / "65s.webm"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=65:sample_rate=48000",
            "-c:a",
            "libopus",
            "-b:a",
            "16k",
            "-f",
            "webm",
            str(webm_65s_path),
        ]
    )

    # Misleading Xing header claiming ~5 s over 61.0 s of valid decodable MP3 frames.
    mp3_61s_path = d / "61s.mp3"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=61:sample_rate=44100",
            "-c:a",
            "libmp3lame",
            "-q:a",
            "9",
            "-id3v2_version",
            "0",
            "-write_id3v1",
            "0",
            str(mp3_61s_path),
        ]
    )
    mp3_mislead_raw = bytearray(mp3_61s_path.read_bytes())
    tag_idx = mp3_mislead_raw.find(b"Xing")
    if tag_idx == -1:
        tag_idx = mp3_mislead_raw.find(b"Info")
    assert tag_idx != -1, "Expected Xing/Info header in VBR MP3 fixture"
    # Patch frame count (offset +8 from Xing/Info) to 191 frames (~5 s at 44.1 kHz).
    struct.pack_into(">I", mp3_mislead_raw, tag_idx + 8, 191)

    # 62 s MP3 corrupted near the end so full decode fails (UNDECODABLE) before duration check.
    mp3_62s_path = d / "62s.mp3"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=62:sample_rate=44100",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "32k",
            "-id3v2_version",
            "0",
            "-write_id3v1",
            "0",
            str(mp3_62s_path),
        ]
    )
    mp3_corrupt_raw = bytearray(mp3_62s_path.read_bytes())
    mp3_corrupt_raw[-2048:-1024] = b"\xff\x00\xab\xcd" * 256

    # Valid MP4/M4A container carrying only a video stream (0 audio streams).
    m4a_no_audio_path = d / "no_audio.m4a"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=16x16:d=1",
            "-c:v",
            "mpeg4",
            "-f",
            "mp4",
            str(m4a_no_audio_path),
        ]
    )

    return AudioFixtures(
        wav_5s=wav_5s,
        wav_60_00s=wav_60_00s,
        wav_60_04s=wav_60_04s,
        wav_61s=wav_61s,
        wav_exact_20mb=wav_exact_20mb,
        wav_zero_samples=wav_zero_samples,
        mp3_5s=mp3_5s_path.read_bytes(),
        mp3_misleading_header_61s=bytes(mp3_mislead_raw),
        mp3_mid_corrupt_62s=bytes(mp3_corrupt_raw),
        m4a_5s=m4a_5s_path.read_bytes(),
        m4a_no_audio_stream=m4a_no_audio_path.read_bytes(),
        webm_5s=webm_5s_path.read_bytes(),
        webm_65s=webm_65s_path.read_bytes(),
        ogg_5s=ogg_5s_path.read_bytes(),
        flac_5s=flac_5s_path.read_bytes(),
        corrupt_bytes=b"NOT_AUDIO_CORRUPT_DATA_" * 64,
    )


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    """Return a fresh per-test SQLite path, never touching backend/data/yappify.db."""
    path = (tmp_path / "test.db").resolve()
    assert path != DEMO_DB_PATH
    return path


@pytest.fixture()
def client(db_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    """Provide a FastAPI TestClient wired to an isolated temporary SQLite database."""
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    app = load_app()
    with _make_test_client(app) as c:
        yield c


@pytest.fixture()
def client_factory(monkeypatch: pytest.MonkeyPatch):
    """Create a TestClient bound to a given db_path and optional environment overrides."""

    def _factory(
        target_db_path: Path,
        *,
        env: dict[str, str] | None = None,
    ) -> Any:
        assert target_db_path.resolve() != DEMO_DB_PATH
        monkeypatch.setenv("YAPPIFY_DB_PATH", str(target_db_path))
        if env:
            for key, value in env.items():
                monkeypatch.setenv(key, value)
        app = load_app()
        return _make_test_client(app)

    return _factory


def assert_error_response(
    response: Any,
    *,
    status_code: int,
    code: str,
    details: Any = None,
    expected_message: str | None = None,
    check_details_exact: bool = True,
) -> dict[str, Any]:
    """Assert the §5 error response contract (`{error: {code, message, details}}`)."""
    assert response.status_code == status_code, (
        f"Expected HTTP {status_code} ({code}), got {response.status_code}: {response.text}"
    )
    payload = response.json()
    assert set(payload.keys()) == {"error"}
    err = payload["error"]
    assert set(err.keys()) == {"code", "message", "details"}
    assert err["code"] == code
    expected_msg = expected_message if expected_message is not None else ERROR_MESSAGES[code]
    assert err["message"] == expected_msg
    if check_details_exact:
        assert err["details"] == details
    return err


def assert_valid_clip_common(
    clip: dict[str, Any],
    *,
    source: str,
    mime_type: str,
    byte_size: int,
) -> int:
    """Assert fields common to UploadClipResponse and RecordingClipResponse (§7)."""
    assert isinstance(clip["id"], str)
    assert CLIP_ID_RE.match(clip["id"]), f"Invalid clip id format: {clip['id']!r}"
    assert clip["ownerId"] == MOCK_USER_ID
    assert clip["status"] == "unpublished"
    assert clip["source"] == source
    assert clip["mimeType"] == mime_type
    assert clip["byteSize"] == byte_size
    assert clip["audioUrl"] == f"/api/clips/{clip['id']}/audio"
    assert isinstance(clip["durationSeconds"], (int, float))
    assert math.isfinite(clip["durationSeconds"])
    created_at = datetime.fromisoformat(clip["createdAt"].replace("Z", "+00:00"))
    assert created_at.tzinfo is not None
    return int(clip["id"].split("-", 1)[1])


def corrupt_clip_sha256_in_db(db_path: Path, clip_id: str) -> None:
    """Modify stored clips.sha256 directly via sqlite3 while satisfying CHECK hex constraints."""
    numeric_id = int(clip_id.split("-", 1)[1])
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT sha256 FROM clips WHERE id = ?", (numeric_id,)).fetchone()
        assert row is not None, f"Clip {clip_id} not found in {db_path}"
        current_sha = row[0]
        bad_sha = ("0" * 64) if current_sha != ("0" * 64) else ("f" * 64)
        conn.execute("UPDATE clips SET sha256 = ? WHERE id = ?", (bad_sha, numeric_id))
        conn.commit()


def install_write_failure_triggers(db_path: Path) -> None:
    """Install SQLite triggers on `clips` so writes abort and roll back cleanly."""
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS test_abort_clips_delete
            BEFORE DELETE ON clips
            BEGIN
                SELECT RAISE(ABORT, 'injected storage failure on delete');
            END;
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS test_abort_clips_insert
            BEFORE INSERT ON clips
            BEGIN
                SELECT RAISE(ABORT, 'injected storage failure on insert');
            END;
            """
        )
        conn.commit()


def remove_write_failure_triggers(db_path: Path) -> None:
    """Drop injected SQLite write-failure triggers on `clips`."""
    with sqlite3.connect(db_path) as conn:
        conn.execute("DROP TRIGGER IF EXISTS test_abort_clips_delete;")
        conn.execute("DROP TRIGGER IF EXISTS test_abort_clips_insert;")
        conn.commit()
