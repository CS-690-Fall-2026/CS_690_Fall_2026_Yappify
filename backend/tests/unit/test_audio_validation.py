"""Unit tests for FFprobe/FFmpeg audio validation and sample-derived duration."""

from __future__ import annotations

import hashlib
import io
import json
import logging
import math
import os
import struct
import subprocess
import sys
import wave
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient

from app import audio_validation  # noqa: E402
from app.config import (  # noqa: E402
    DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS,
    DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS,
    load_settings,
)
from app.errors import ApiError  # noqa: E402
from app.main import create_app  # noqa: E402


def _make_wav_bytes(
    *,
    duration_seconds: float | None = None,
    num_samples: int | None = None,
    sample_rate: int = 48_000,
) -> bytes:
    if num_samples is None:
        assert duration_seconds is not None
        num_samples = round(duration_seconds * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        if num_samples > 0:
            period = min(sample_rate, num_samples)
            one_sec = bytearray(period * 2)
            for i in range(period):
                val = int(10_000 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
                struct.pack_into("<h", one_sec, i * 2, val)
            full, rem = divmod(num_samples, period)
            wf.writeframesraw(bytes(one_sec) * full + bytes(one_sec[: rem * 2]))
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
class UnitAudioFixtures:
    wav_2s: bytes
    wav_60s: bytes
    wav_60_04s: bytes
    wav_zero: bytes
    mp3_2s: bytes
    m4a_2s: bytes
    m4a_video_only: bytes
    webm_2s: bytes
    flac_2s: bytes


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory: pytest.TempPathFactory) -> UnitAudioFixtures:
    d = tmp_path_factory.mktemp("unit_audio_fixtures")
    wav_2s = _make_wav_bytes(duration_seconds=2.0)
    wav_2s_path = d / "2s.wav"
    wav_2s_path.write_bytes(wav_2s)

    mp3_2s_path = d / "2s.mp3"
    _run_ffmpeg(["-i", str(wav_2s_path), "-c:a", "libmp3lame", "-b:a", "64k", str(mp3_2s_path)])

    m4a_2s_path = d / "2s.m4a"
    _run_ffmpeg(["-i", str(wav_2s_path), "-c:a", "aac", "-b:a", "64k", "-f", "ipod", str(m4a_2s_path)])

    webm_2s_path = d / "2s.webm"
    _run_ffmpeg(["-i", str(wav_2s_path), "-c:a", "libopus", "-b:a", "24k", "-f", "webm", str(webm_2s_path)])

    flac_2s_path = d / "2s.flac"
    _run_ffmpeg(["-i", str(wav_2s_path), "-c:a", "flac", "-f", "flac", str(flac_2s_path)])

    m4a_video_only_path = d / "video_only.m4a"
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
            str(m4a_video_only_path),
        ]
    )

    return UnitAudioFixtures(
        wav_2s=wav_2s,
        wav_60s=_make_wav_bytes(duration_seconds=60.0, sample_rate=44_100),
        wav_60_04s=_make_wav_bytes(duration_seconds=60.04, sample_rate=48_000),
        wav_zero=_make_wav_bytes(num_samples=0),
        mp3_2s=mp3_2s_path.read_bytes(),
        m4a_2s=m4a_2s_path.read_bytes(),
        m4a_video_only=m4a_video_only_path.read_bytes(),
        webm_2s=webm_2s_path.read_bytes(),
        flac_2s=flac_2s_path.read_bytes(),
    )


def test_accepts_valid_wav_mp3_m4a_and_computes_exact_fraction(
    fixtures: UnitAudioFixtures,
) -> None:
    """Valid WAV/MP3/M4A upload bytes validate with exact Fraction duration and SHA-256."""
    for data, fmt, mime in [
        (fixtures.wav_2s, "wav", "audio/wav"),
        (fixtures.mp3_2s, "mp3", "audio/mpeg"),
        (fixtures.m4a_2s, "m4a", "audio/mp4"),
    ]:
        res = audio_validation.validate_upload_audio(
            data,
            declared_format=fmt,  # type: ignore[arg-type]
            normalized_mime=mime,
        )
        assert res.data == data
        assert res.sha256 == hashlib.sha256(data).hexdigest()
        assert res.mime_type == mime
        assert isinstance(res.duration, Fraction)
        assert Fraction(1, 1) < res.duration < Fraction(3, 1)

    exact_60 = audio_validation.validate_upload_audio(
        fixtures.wav_60s,
        declared_format="wav",
        normalized_mime="audio/wav",
    )
    assert exact_60.duration == Fraction(60, 1)

    with pytest.raises(ApiError) as over_exc:
        audio_validation.validate_upload_audio(
            fixtures.wav_60_04s,
            declared_format="wav",
            normalized_mime="audio/wav",
        )
    assert over_exc.value.code == "DURATION_LIMIT"
    assert over_exc.value.status_code == 422


def test_corrupt_video_only_mismatch_and_zero_samples(
    fixtures: UnitAudioFixtures,
) -> None:
    """Reject corrupt bytes, video-only containers, format mismatches, and zero samples."""
    with pytest.raises(ApiError) as corrupt_exc:
        audio_validation.validate_upload_audio(
            b"CORRUPT_NOT_AUDIO_" * 32,
            declared_format="wav",
            normalized_mime="audio/wav",
        )
    assert corrupt_exc.value.code == "INVALID_AUDIO"
    assert corrupt_exc.value.details == {"reason": "UNDECODABLE"}

    with pytest.raises(ApiError) as video_exc:
        audio_validation.validate_upload_audio(
            fixtures.m4a_video_only,
            declared_format="m4a",
            normalized_mime="audio/mp4",
        )
    assert video_exc.value.code == "INVALID_AUDIO"
    assert video_exc.value.details == {"reason": "NO_AUDIO_STREAM"}

    with pytest.raises(ApiError) as mismatch_exc:
        audio_validation.validate_upload_audio(
            fixtures.wav_2s,
            declared_format="mp3",
            normalized_mime="audio/mpeg",
        )
    assert mismatch_exc.value.code == "INVALID_AUDIO"
    assert mismatch_exc.value.details == {"reason": "CONTENT_FORMAT_MISMATCH"}

    with pytest.raises(ApiError) as zero_exc:
        audio_validation.validate_upload_audio(
            fixtures.wav_zero,
            declared_format="wav",
            normalized_mime="audio/wav",
        )
    assert zero_exc.value.code == "INVALID_AUDIO"
    assert zero_exc.value.details == {"reason": "UNDECODABLE"}


def test_recording_container_mapping_and_unsupported_container(
    fixtures: UnitAudioFixtures,
) -> None:
    """Recordings derive MIME from container and reject unsupported containers."""
    rec = audio_validation.validate_recording_audio(
        fixtures.webm_2s,
        declared_mime="audio/webm",
    )
    assert rec.mime_type == "audio/webm"
    assert isinstance(rec.duration, Fraction)
    assert rec.duration > 0

    with pytest.raises(ApiError) as unsupported_exc:
        audio_validation.validate_recording_audio(
            fixtures.flac_2s,
            declared_mime="audio/flac",
        )
    assert unsupported_exc.value.code == "INVALID_AUDIO"
    assert unsupported_exc.value.details == {"reason": "UNSUPPORTED_CONTAINER"}

    with pytest.raises(ApiError) as mismatch_exc:
        audio_validation.validate_recording_audio(
            fixtures.webm_2s,
            declared_mime="audio/ogg",
        )
    assert mismatch_exc.value.code == "INVALID_AUDIO"
    assert mismatch_exc.value.details == {"reason": "CONTENT_FORMAT_MISMATCH"}


def test_missing_sample_rate_and_stderr_line_on_zero_exit_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing/zero probed sample_rate and stderr error lines with exit 0 both reject as UNDECODABLE."""
    sample_file = tmp_path / "dummy.wav"
    sample_file.write_bytes(b"RIFF")

    fake_probe_payload = {
        "format": {"format_name": "wav", "duration": "2.0"},
        "streams": [{"codec_type": "audio", "disposition": {"attached_pic": 0}}],
    }

    def fake_run(*_args: object, **_kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(fake_probe_payload).encode("utf-8"),
            stderr=b"",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(ApiError) as rate_exc:
        audio_validation.probe_audio_file("/usr/bin/ffprobe", sample_file)
    assert rate_exc.value.code == "INVALID_AUDIO"
    assert rate_exc.value.details == {"reason": "UNDECODABLE"}

    # Shim ffmpeg exiting 0 while writing an error line to stderr
    shim_bin = tmp_path / "shim_bin"
    shim_bin.mkdir()
    shim_ffmpeg = shim_bin / "ffmpeg"
    shim_ffmpeg.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "sys.stdout.buffer.write(b'\\x01\\x00' * 100)\n"
        "sys.stderr.write('Error while decoding stream #0:0\\n')\n"
        "sys.exit(0)\n",
        encoding="utf-8",
    )
    shim_ffmpeg.chmod(0o755)
    with pytest.raises(ApiError) as stderr_exc:
        audio_validation.decode_audio_file(
            str(shim_ffmpeg),
            sample_file,
            sample_rate=48_000,
            timeout_seconds=5.0,
        )
    assert stderr_exc.value.code == "INVALID_AUDIO"
    assert stderr_exc.value.details == {"reason": "UNDECODABLE"}


def test_timeout_defaults_and_env_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Config exposes 30s upload / 120s recording defaults and honors env timeout overrides."""
    monkeypatch.delenv("YAPPIFY_DECODE_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("YAPPIFY_PROBE_TIMEOUT_SECONDS", raising=False)
    settings = load_settings()
    assert DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS == 30.0
    assert DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS == 120.0
    assert settings.upload_decode_timeout_seconds == 30.0
    assert settings.recording_decode_timeout_seconds == 120.0

    monkeypatch.setenv("YAPPIFY_DECODE_TIMEOUT_SECONDS", "0.05")
    overridden = load_settings()
    assert overridden.upload_decode_timeout_seconds == pytest.approx(0.05)
    assert overridden.recording_decode_timeout_seconds == pytest.approx(0.05)

    # Verify validate_upload_audio/validate_recording_audio pass config defaults to decode_audio_file
    observed_timeouts: list[float] = []
    monkeypatch.delenv("YAPPIFY_DECODE_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setattr(
        audio_validation,
        "check_decoders_available",
        lambda: ("/usr/bin/ffprobe", "/usr/bin/ffmpeg"),
    )
    monkeypatch.setattr(
        audio_validation,
        "probe_audio_file",
        lambda *_a, **_kw: audio_validation.ProbedAudio(
            container="wav",
            audio_stream_count=1,
            sample_rate=48_000,
            container_duration=1.0,
        ),
    )

    def fake_decode(_ffmpeg: str, _tmp: Path, *, sample_rate: int, timeout_seconds: float) -> int:
        observed_timeouts.append(timeout_seconds)
        return sample_rate * 2

    monkeypatch.setattr(audio_validation, "decode_audio_file", fake_decode)
    audio_validation.validate_upload_audio(
        b"WAV", declared_format="wav", normalized_mime="audio/wav"
    )
    audio_validation.validate_recording_audio(b"WAV")
    assert observed_timeouts == [30.0, 120.0]


def test_decode_timeout_reaps_process(tmp_path: Path) -> None:
    """decode_audio_file kills timed-out ffmpeg subprocess and raises DECODE_TIMEOUT."""
    shim_bin = tmp_path / "timeout_bin"
    shim_bin.mkdir()
    slow_ffmpeg = shim_bin / "ffmpeg"
    slow_ffmpeg.write_text(
        f"#!{sys.executable}\nimport time\ntime.sleep(30)\n",
        encoding="utf-8",
    )
    slow_ffmpeg.chmod(0o755)
    dummy = tmp_path / "in.wav"
    dummy.write_bytes(b"RIFF")

    with pytest.raises(ApiError) as timeout_exc:
        audio_validation.decode_audio_file(
            str(slow_ffmpeg),
            dummy,
            sample_rate=48_000,
            timeout_seconds=0.05,
        )
    assert timeout_exc.value.code == "INVALID_AUDIO"
    assert timeout_exc.value.details == {"reason": "DECODE_TIMEOUT"}


def test_decoder_unavailable_per_call_path_and_duration_warning(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """shutil.which is evaluated per call (503 on missing/non-exec), and >1s mismatch logs warning."""
    empty_bin = tmp_path / "empty_bin"
    empty_bin.mkdir()
    monkeypatch.setenv("PATH", str(empty_bin))
    with pytest.raises(ApiError) as missing_exc:
        audio_validation.check_decoders_available()
    assert missing_exc.value.code == "DECODER_UNAVAILABLE"
    assert missing_exc.value.status_code == 503

    for tool in ("ffprobe", "ffmpeg"):
        stub = empty_bin / tool
        stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        os.chmod(stub, 0o644)
    with pytest.raises(ApiError) as non_exec_exc:
        audio_validation.check_decoders_available()
    assert non_exec_exc.value.code == "DECODER_UNAVAILABLE"
    assert non_exec_exc.value.status_code == 503

    with caplog.at_level(logging.INFO, logger=audio_validation.logger.name):
        audio_validation._log_duration_comparison(Fraction(5, 1), 5.2)
        assert not [r for r in caplog.records if r.levelno >= logging.WARNING]
        audio_validation._log_duration_comparison(Fraction(10, 1), 5.0)
        assert any(r.levelno == logging.WARNING for r in caplog.records)


def test_filename_and_declared_format_helpers() -> None:
    """Filename sanitization preserves case/extension, strips dirs, and rejects invalid inputs."""
    assert audio_validation.sanitize_filename("sub/dir/Clip.WAV") == "Clip.WAV"
    assert audio_validation.sanitize_filename("C:\\fakepath\\song.mp3") == "song.mp3"
    assert audio_validation.sanitize_filename("") is None
    assert audio_validation.sanitize_filename("   ") is None
    assert audio_validation.sanitize_filename("sub/dir/") is None
    assert audio_validation.sanitize_filename("a" * 256) is None

    assert audio_validation.validate_upload_declared_format("clip.WAV", "audio/x-wav") == (
        "wav",
        "audio/wav",
    )
    assert audio_validation.validate_upload_declared_format(
        "song.mp3", "application/octet-stream"
    ) == ("mp3", "audio/mpeg")
    with pytest.raises(ApiError) as bad_ext:
        audio_validation.validate_upload_declared_format("clip.ogg", "audio/ogg")
    assert bad_ext.value.code == "UNSUPPORTED_FORMAT"
    assert bad_ext.value.status_code == 415

    assert audio_validation.parse_recording_declared_mime("audio/webm;codecs=opus") == "audio/webm"
    assert audio_validation.parse_recording_declared_mime("application/octet-stream") is None
    assert audio_validation.parse_recording_declared_mime(None) is None
    with pytest.raises(ApiError) as bad_rec_mime:
        audio_validation.parse_recording_declared_mime("video/webm")
    assert bad_rec_mime.value.code == "UNSUPPORTED_FORMAT"
    assert bad_rec_mime.value.details == {"reason": "DECLARED_TYPE_NOT_AUDIO"}

    for malformed in ("", "   ", ";codecs=opus"):
        with pytest.raises(ApiError) as empty_rec:
            audio_validation.parse_recording_declared_mime(malformed)
        assert empty_rec.value.status_code == 415
        assert empty_rec.value.code == "UNSUPPORTED_FORMAT"
        assert empty_rec.value.details == {"reason": "DECLARED_TYPE_NOT_AUDIO"}

        with pytest.raises(ApiError) as empty_up:
            audio_validation.validate_upload_declared_format("clip.wav", malformed)
        assert empty_up.value.status_code == 415
        assert empty_up.value.code == "UNSUPPORTED_FORMAT"
        assert empty_up.value.details is None


def test_probe_audio_file_timeout_raises_decode_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """probe_audio_file converts subprocess.TimeoutExpired into 422 INVALID_AUDIO DECODE_TIMEOUT."""
    sample_file = tmp_path / "sample.wav"
    sample_file.write_bytes(b"RIFF")

    def raise_timeout(*_args: object, **_kwargs: object) -> object:
        raise subprocess.TimeoutExpired(cmd=["ffprobe"], timeout=10.0)

    monkeypatch.setattr(subprocess, "run", raise_timeout)
    with pytest.raises(ApiError) as exc_info:
        audio_validation.probe_audio_file("/usr/bin/ffprobe", sample_file)
    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "INVALID_AUDIO"
    assert exc_info.value.details == {"reason": "DECODE_TIMEOUT"}


def test_write_temp_audio_cleans_up_on_write_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """_write_temp_audio unlinks the created temp file if writing or flushing fails."""
    import tempfile as std_tempfile

    created_paths: list[Path] = []
    real_ntf = std_tempfile.NamedTemporaryFile

    class FailingWriter:
        def __init__(self, inner: object) -> None:
            self._inner = inner
            self.name = getattr(inner, "name")
            created_paths.append(Path(self.name))

        def __enter__(self) -> FailingWriter:
            self._inner.__enter__()  # type: ignore[attr-defined]
            return self

        def __exit__(self, *args: object) -> object:
            return self._inner.__exit__(*args)  # type: ignore[attr-defined]

        def write(self, _data: bytes) -> int:
            raise OSError("simulated disk full")

        def flush(self) -> None:
            pass

    def fake_ntf(*args: object, **kwargs: object) -> FailingWriter:
        kwargs["dir"] = str(tmp_path)
        return FailingWriter(real_ntf(*args, **kwargs))

    monkeypatch.setattr(audio_validation.tempfile, "NamedTemporaryFile", fake_ntf)
    with pytest.raises(OSError, match="simulated disk full"):
        audio_validation._write_temp_audio(b"DATA", suffix=".wav")
    assert len(created_paths) == 1
    assert not created_paths[0].exists()


def test_vr02_precedence_and_recording_slot_preservation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fixtures: UnitAudioFixtures,
) -> None:
    """VR-02 precedence (415 > 400 > 422) and corrupt recording preserves prior slot."""
    db_file = tmp_path / "vr02.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_file))
    app = create_app()

    with TestClient(app) as client:
        r415 = client.post(
            "/api/recordings",
            content=b"",
            headers={"Content-Type": "text/plain"},
        )
        assert r415.status_code == 415
        assert r415.json()["error"]["code"] == "UNSUPPORTED_FORMAT"
        assert r415.json()["error"]["details"] == {"reason": "DECLARED_TYPE_NOT_AUDIO"}

        r400 = client.post(
            "/api/recordings",
            content=b"",
            headers={"Content-Type": "application/octet-stream"},
        )
        assert r400.status_code == 400
        assert r400.json()["error"]["code"] == "UPLOAD_FAILED"

        r_mismatch = client.post(
            "/api/recordings",
            content=fixtures.webm_2s,
            headers={"Content-Type": "audio/ogg"},
        )
        assert r_mismatch.status_code == 422
        assert r_mismatch.json()["error"]["code"] == "INVALID_AUDIO"
        assert r_mismatch.json()["error"]["details"] == {
            "reason": "CONTENT_FORMAT_MISMATCH"
        }

        first = client.post(
            "/api/recordings",
            content=fixtures.webm_2s,
            headers={"Content-Type": "audio/webm"},
        )
        assert first.status_code == 201
        first_clip = first.json()

        bad = client.post(
            "/api/recordings",
            content=b"CORRUPT_RECORDING_BYTES" * 16,
            headers={"Content-Type": "audio/webm"},
        )
        assert bad.status_code == 422
        assert bad.json()["error"]["code"] == "INVALID_AUDIO"

        current = client.get("/api/recordings/current")
        assert current.status_code == 200
        assert current.json() == first_clip
