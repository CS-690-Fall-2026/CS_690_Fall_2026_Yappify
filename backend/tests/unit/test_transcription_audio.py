"""Unit tests for bounded transcription decoding (docs/design/S-11.md §4.4, §6.4, §6.5). Requires ffmpeg."""

from __future__ import annotations

import ast
import io
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.transcription import audio as tx_audio  # noqa: E402
from app.transcription.engine import BYTES_PER_SECOND, JobAbandoned, TranscriptionError  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not on PATH")


def _never() -> bool:
    return False


def _wav(seconds: float, rate: int = 44_100) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = int(seconds * rate)
        w.writeframes(
            b"".join(struct.pack("<hh", v, v) for v in (int(8000 * math.sin(i / 10)) for i in range(frames)))
        )
    return buf.getvalue()


def test_decodes_to_16k_mono_float32() -> None:
    pcm = tx_audio.decode_to_pcm(_wav(1.0), max_seconds=10, timeout_seconds=30, should_stop=_never)
    assert isinstance(pcm, bytearray)
    assert len(pcm) % 4 == 0
    assert abs(len(pcm) - BYTES_PER_SECOND) <= 4 * 64  # 1 s at 16 kHz, within resampler padding


def test_memory_cap_fails_with_audio_too_long() -> None:
    assert tx_audio.max_pcm_bytes(600) == 38_400_000
    with pytest.raises(TranscriptionError) as err:
        tx_audio.decode_to_pcm(_wav(3.0), max_seconds=1.0, timeout_seconds=30, should_stop=_never)
    assert err.value.code == "AUDIO_TOO_LONG"


def test_undecodable_bytes_fail_with_decode_failed() -> None:
    with pytest.raises(TranscriptionError) as err:
        tx_audio.decode_to_pcm(b"definitely not audio" * 50, max_seconds=10, timeout_seconds=30, should_stop=_never)
    assert err.value.code == "AUDIO_DECODE_FAILED"


def test_missing_ffmpeg_fails_with_decode_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tx_audio.shutil, "which", lambda _name: None)
    with pytest.raises(TranscriptionError) as err:
        tx_audio.decode_to_pcm(_wav(0.5), max_seconds=10, timeout_seconds=30, should_stop=_never)
    assert err.value.code == "AUDIO_DECODE_FAILED"


def _slow_ffmpeg(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make 'ffmpeg' a process that never writes and never exits on its own."""
    real_popen = subprocess.Popen

    def popen(cmd, **kwargs):  # type: ignore[no-untyped-def]
        return real_popen([sys.executable, "-c", "import time; time.sleep(60)"], **kwargs)

    monkeypatch.setattr(tx_audio.subprocess, "Popen", popen)


def test_decode_timeout_is_hard(monkeypatch: pytest.MonkeyPatch) -> None:
    _slow_ffmpeg(monkeypatch)
    started = time.monotonic()
    with pytest.raises(TranscriptionError) as err:
        tx_audio.decode_to_pcm(_wav(0.5), max_seconds=10, timeout_seconds=0.3, should_stop=_never)
    assert err.value.code == "AUDIO_DECODE_FAILED"
    assert time.monotonic() - started < 5


def test_stop_request_kills_decoder(monkeypatch: pytest.MonkeyPatch) -> None:
    _slow_ffmpeg(monkeypatch)
    started = time.monotonic()
    with pytest.raises(JobAbandoned):
        tx_audio.decode_to_pcm(
            _wav(0.5), max_seconds=10, timeout_seconds=30, should_stop=lambda: time.monotonic() - started > 0.2
        )
    assert time.monotonic() - started < 5


def test_temp_file_removed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(tx_audio.tempfile, "tempdir", str(tmp_path))
    tx_audio.decode_to_pcm(_wav(0.2), max_seconds=10, timeout_seconds=30, should_stop=_never)
    with pytest.raises(TranscriptionError):
        tx_audio.decode_to_pcm(b"junk" * 10, max_seconds=10, timeout_seconds=30, should_stop=_never)
    assert list(tmp_path.iterdir()) == []


def _imported_modules(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def test_validation_and_transcription_decode_never_import_pyav() -> None:
    """§4.4: installing PyAV with faster-whisper must not change how audio is validated or decoded."""
    for relative in ("app/audio_validation.py", "app/transcription/audio.py"):
        imported = _imported_modules(BACKEND_DIR / relative)
        assert "av" not in imported and "faster_whisper" not in imported, relative


def test_app_startup_never_imports_faster_whisper_or_av() -> None:
    code = (
        "import os, sys\n"
        "os.environ['YAPPIFY_DB_PATH'] = sys.argv[1]\n"
        "os.environ['YAPPIFY_TRANSCRIPTION_ENGINE'] = 'faster-whisper'\n"
        "from fastapi.testclient import TestClient\n"
        "from app.main import create_app\n"
        "with TestClient(create_app()) as c:\n"
        "    assert c.get('/api/health').status_code == 200\n"
        "bad = [m for m in ('faster_whisper', 'av', 'ctranslate2') if m in sys.modules]\n"
        "assert not bad, bad\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        with_db = str(Path(tmp) / "startup.db")
        result = subprocess.run(
            [sys.executable, "-c", code, with_db],
            cwd=str(BACKEND_DIR),
            capture_output=True,
            text=True,
            timeout=120,
        )
    assert result.returncode == 0, result.stderr[-2000:]
