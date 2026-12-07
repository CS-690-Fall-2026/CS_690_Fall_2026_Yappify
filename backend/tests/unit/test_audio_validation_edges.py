"""Edge-case unit tests for backend/app/audio_validation.py defensive branches."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import audio_validation  # noqa: E402
from app.errors import ApiError  # noqa: E402


def test_sanitize_filename_and_numeric_parsers_edges() -> None:
    """sanitize_filename and probe number parsers reject non-strings, dots, bools, and non-finite inputs."""
    assert audio_validation.sanitize_filename(123) is None  # type: ignore[arg-type]
    assert audio_validation.sanitize_filename(".") is None
    assert audio_validation.sanitize_filename("..") is None
    assert audio_validation.sanitize_filename("sub/..") is None

    assert audio_validation._parse_finite_duration("bad") is None
    assert audio_validation._parse_finite_duration(object()) is None
    assert audio_validation._parse_finite_duration("nan") is None
    assert audio_validation._parse_finite_duration("inf") is None
    assert audio_validation._parse_finite_duration("1.5") == pytest.approx(1.5)

    assert audio_validation._parse_positive_sample_rate(True) is None
    assert audio_validation._parse_positive_sample_rate(False) is None
    assert audio_validation._parse_positive_sample_rate("bad") is None
    assert audio_validation._parse_positive_sample_rate(object()) is None
    assert audio_validation._parse_positive_sample_rate(0) is None
    assert audio_validation._parse_positive_sample_rate(-44100) is None
    assert audio_validation._parse_positive_sample_rate("48000") == 48000


def test_probe_audio_file_error_and_malformed_json_branches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """probe_audio_file maps OSError to 503 and malformed JSON/format/streams cleanly."""
    sample = tmp_path / "sample.wav"
    sample.write_bytes(b"RIFF")

    def raise_oserror(*_a: object, **_kw: object) -> object:
        raise OSError("ffprobe missing")

    monkeypatch.setattr(subprocess, "run", raise_oserror)
    with pytest.raises(ApiError) as os_exc:
        audio_validation.probe_audio_file("/usr/bin/ffprobe", sample)
    assert os_exc.value.status_code == 503
    assert os_exc.value.code == "DECODER_UNAVAILABLE"

    bad_outputs = [
        b"\xff\xfe",  # invalid UTF-8
        b"{bad json",  # invalid JSON
        b"[]",  # non-dict JSON
        json.dumps({"format": "not-a-dict"}).encode("utf-8"),  # invalid format
        json.dumps({"format": {"format_name": ""}}).encode("utf-8"),  # empty format_name
    ]
    for stdout in bad_outputs:
        monkeypatch.setattr(
            subprocess,
            "run",
            lambda *_a, _out=stdout, **_kw: SimpleNamespace(
                returncode=0, stdout=_out, stderr=b""
            ),
        )
        with pytest.raises(ApiError) as exc_info:
            audio_validation.probe_audio_file("/usr/bin/ffprobe", sample)
        assert exc_info.value.code == "INVALID_AUDIO"
        assert exc_info.value.details == {"reason": "UNDECODABLE"}

    # Non-list streams falls back to 0 audio streams
    non_list_streams = json.dumps(
        {"format": {"format_name": "wav"}, "streams": "unexpected"}
    ).encode("utf-8")
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_a, **_kw: SimpleNamespace(
            returncode=0, stdout=non_list_streams, stderr=b""
        ),
    )
    probed = audio_validation.probe_audio_file("/usr/bin/ffprobe", sample)
    assert probed.audio_stream_count == 0
    assert probed.sample_rate == 0


def test_decode_audio_file_edge_failures_and_timeouts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """decode_audio_file handles <=0 sample rate, Popen OSError, BlockingIOError, and timeout branches."""
    sample = tmp_path / "in.wav"
    sample.write_bytes(b"RIFF")

    # sample_rate <= 0
    with pytest.raises(ApiError) as sr_exc:
        audio_validation.decode_audio_file(
            "/usr/bin/ffmpeg", sample, sample_rate=0, timeout_seconds=5.0
        )
    assert sr_exc.value.code == "INVALID_AUDIO"
    assert sr_exc.value.details == {"reason": "UNDECODABLE"}

    # Popen OSError -> 503 DECODER_UNAVAILABLE
    real_popen = subprocess.Popen
    monkeypatch.setattr(
        subprocess,
        "Popen",
        lambda *_a, **_kw: (_ for _ in ()).throw(OSError("exec failed")),
    )
    with pytest.raises(ApiError) as popen_exc:
        audio_validation.decode_audio_file(
            "/usr/bin/ffmpeg", sample, sample_rate=48_000, timeout_seconds=5.0
        )
    assert popen_exc.value.status_code == 503
    assert popen_exc.value.code == "DECODER_UNAVAILABLE"
    monkeypatch.setattr(subprocess, "Popen", real_popen)

    # Shim script that emits 4 PCM bytes and exits 0 quickly
    shim = tmp_path / "fast_ffmpeg.py"
    shim.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "sys.stdout.buffer.write(b'\\x01\\x00\\x02\\x00')\n"
        "sys.stdout.buffer.flush()\n",
        encoding="utf-8",
    )
    shim.chmod(0o755)

    # Immediate expired deadline before select loop (line 350-351)
    with pytest.raises(ApiError) as neg_timeout_exc:
        audio_validation.decode_audio_file(
            str(shim), sample, sample_rate=48_000, timeout_seconds=-0.01
        )
    assert neg_timeout_exc.value.details == {"reason": "DECODE_TIMEOUT"}

    # BlockingIOError on the first os.read of the decoder's pipes (lines 366-367).
    # Only the decoder's stdout/stderr fds are affected: os is a shared module,
    # and subprocess.Popen itself calls os.read on its internal exec-status pipe
    # (observed on CPython 3.13.2), which would otherwise consume the injected error.
    real_read = os.read
    decoder_fds: set[int] = set()
    raised_blocking = False

    def recording_popen(*args, **kwargs):
        proc = real_popen(*args, **kwargs)
        decoder_fds.update({proc.stdout.fileno(), proc.stderr.fileno()})
        return proc

    def flaky_read(fd: int, n: int) -> bytes:
        nonlocal raised_blocking
        if fd in decoder_fds and not raised_blocking:
            raised_blocking = True
            raise BlockingIOError("would block")
        return real_read(fd, n)

    monkeypatch.setattr(audio_validation.subprocess, "Popen", recording_popen)
    monkeypatch.setattr(audio_validation.os, "read", flaky_read)
    assert (
        audio_validation.decode_audio_file(
            str(shim), sample, sample_rate=48_000, timeout_seconds=5.0
        )
        == 4
    )
    assert raised_blocking
    monkeypatch.setattr(audio_validation.os, "read", real_read)
    monkeypatch.setattr(audio_validation.subprocess, "Popen", real_popen)

    # Post-loop expired deadline (lines 380-381)
    ticks = iter([0.0, 0.1, 0.1, 10.0])
    monkeypatch.setattr(audio_validation.time, "monotonic", lambda: next(ticks, 10.0))
    with pytest.raises(ApiError) as post_loop_exc:
        audio_validation.decode_audio_file(
            str(shim), sample, sample_rate=48_000, timeout_seconds=1.0
        )
    assert post_loop_exc.value.details == {"reason": "DECODE_TIMEOUT"}

    # proc.wait raising TimeoutExpired (lines 384-386)
    monkeypatch.undo()

    class _FakePipe:
        def __init__(self) -> None:
            self._r, self._w = os.pipe()
            os.close(self._w)

        def fileno(self) -> int:
            return self._r

        def close(self) -> None:
            try:
                os.close(self._r)
            except OSError:
                pass

    class _FakeProc:
        def __init__(self) -> None:
            self.stdout = _FakePipe()
            self.stderr = _FakePipe()
            self.returncode = 0
            self._killed = False

        def poll(self) -> int | None:
            return 0 if self._killed else None

        def kill(self) -> None:
            self._killed = True

        def wait(self, timeout: float | None = None) -> int:
            if timeout is not None and not self._killed:
                raise subprocess.TimeoutExpired(cmd=["ffmpeg"], timeout=timeout)
            return 0

    monkeypatch.setattr(subprocess, "Popen", lambda *_a, **_kw: _FakeProc())
    with pytest.raises(ApiError) as wait_exc:
        audio_validation.decode_audio_file(
            "/usr/bin/ffmpeg", sample, sample_rate=48_000, timeout_seconds=5.0
        )
    assert wait_exc.value.details == {"reason": "DECODE_TIMEOUT"}


def test_validate_upload_and_recording_invalid_duration_and_no_audio_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """validate_upload_audio/validate_recording_audio enforce INVALID_DURATION and recording NO_AUDIO_STREAM."""
    monkeypatch.setattr(
        audio_validation,
        "check_decoders_available",
        lambda: ("/usr/bin/ffprobe", "/usr/bin/ffmpeg"),
    )

    # Upload decoded_bytes == 0 -> duration == 0 -> INVALID_DURATION (line 493)
    monkeypatch.setattr(
        audio_validation,
        "probe_audio_file",
        lambda *_a, **_kw: audio_validation.ProbedAudio(
            container="wav",
            audio_stream_count=1,
            sample_rate=48_000,
            container_duration=0.0,
        ),
    )
    monkeypatch.setattr(audio_validation, "decode_audio_file", lambda *_a, **_kw: 0)
    with pytest.raises(ApiError) as up_dur_exc:
        audio_validation.validate_upload_audio(
            b"RIFF", declared_format="wav", normalized_mime="audio/wav"
        )
    assert up_dur_exc.value.code == "INVALID_AUDIO"
    assert up_dur_exc.value.details == {"reason": "INVALID_DURATION"}

    # Recording supported container with 0 audio streams -> NO_AUDIO_STREAM (line 535)
    monkeypatch.setattr(
        audio_validation,
        "probe_audio_file",
        lambda *_a, **_kw: audio_validation.ProbedAudio(
            container="wav",
            audio_stream_count=0,
            sample_rate=0,
            container_duration=None,
        ),
    )
    with pytest.raises(ApiError) as rec_stream_exc:
        audio_validation.validate_recording_audio(b"RIFF")
    assert rec_stream_exc.value.code == "INVALID_AUDIO"
    assert rec_stream_exc.value.details == {"reason": "NO_AUDIO_STREAM"}

    # Recording negative decoded duration -> INVALID_DURATION (line 561)
    monkeypatch.setattr(
        audio_validation,
        "probe_audio_file",
        lambda *_a, **_kw: audio_validation.ProbedAudio(
            container="wav",
            audio_stream_count=1,
            sample_rate=48_000,
            container_duration=None,
        ),
    )
    monkeypatch.setattr(audio_validation, "decode_audio_file", lambda *_a, **_kw: -2)
    with pytest.raises(ApiError) as rec_dur_exc:
        audio_validation.validate_recording_audio(b"RIFF")
    assert rec_dur_exc.value.code == "INVALID_AUDIO"
    assert rec_dur_exc.value.details == {"reason": "INVALID_DURATION"}
