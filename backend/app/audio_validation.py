"""Server-side FFprobe/FFmpeg audio verification and exact sample-based duration."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import selectors
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from app.config import (
    DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS,
    DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS,
    MAX_UPLOAD_DURATION_SECONDS,
    MIN_FFMPEG_VERSION,
    MIN_FFMPEG_VERSION_TEXT,
    get_decode_timeout_seconds,
    get_probe_timeout_seconds,
)
from app.errors import ApiError

logger = logging.getLogger(__name__)

DeclaredFormat = Literal["mp3", "wav", "m4a"]

_MAX_STDERR_BYTES = 64 * 1024
_READ_CHUNK_BYTES = 65_536

_MIME_TOKEN_RE = re.compile(r"^[a-z0-9!#$&^_.+-]+/[a-z0-9!#$&^_.+-]+$")

UPLOAD_EXTENSION_TO_FORMAT: dict[str, DeclaredFormat] = {
    ".mp3": "mp3",
    ".wav": "wav",
    ".m4a": "m4a",
}

UPLOAD_FORMAT_ALLOWED_MIMES: dict[DeclaredFormat, frozenset[str]] = {
    "mp3": frozenset({"audio/mpeg", "audio/mp3"}),
    "wav": frozenset({"audio/wav", "audio/x-wav", "audio/wave"}),
    "m4a": frozenset({"audio/mp4", "audio/x-m4a", "audio/m4a"}),
}

UPLOAD_FORMAT_NORMALIZED_MIME: dict[DeclaredFormat, str] = {
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "m4a": "audio/mp4",
}

UPLOAD_FORMAT_CONTAINER: dict[DeclaredFormat, str] = {
    "wav": "wav",
    "mp3": "mp3",
    "m4a": "mov,mp4,m4a,3gp,3g2,mj2",
}

RECORDING_CONTAINER_TO_MIME: dict[str, str] = {
    "matroska,webm": "audio/webm",
    "ogg": "audio/ogg",
    "mov,mp4,m4a,3gp,3g2,mj2": "audio/mp4",
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
}

_RECORDING_MIME_ALIASES: dict[str, str] = {
    "audio/x-wav": "audio/wav",
    "audio/wave": "audio/wav",
    "audio/mp3": "audio/mpeg",
    "audio/x-m4a": "audio/mp4",
    "audio/m4a": "audio/mp4",
}


@dataclass(frozen=True)
class ProbedAudio:
    """Metadata extracted from ffprobe container/stream inspection."""

    container: str
    audio_stream_count: int
    sample_rate: int
    container_duration: float | None


@dataclass(frozen=True)
class ValidatedAudio:
    """Validated raw audio bytes, digest, normalized/derived MIME, and exact duration."""

    data: bytes
    sha256: str
    mime_type: str
    duration: Fraction


def sanitize_filename(raw: str) -> str | None:
    """Return basename-only filename preserving case and extension (1-255 chars, non-blank)."""
    if not isinstance(raw, str):
        return None
    name = raw.replace("\\", "/").rsplit("/", 1)[-1]
    if not name or not name.strip() or name in {".", ".."}:
        return None
    if len(name) > 255:
        return None
    return name


def _extract_mime_essence(content_type: str | None) -> str | None:
    if content_type is None:
        return None
    return content_type.split(";", 1)[0].strip().lower()


def validate_upload_declared_format(
    file_name: str, content_type: str | None
) -> tuple[DeclaredFormat, str]:
    """Validate upload extension and declared Content-Type per VR-01 step 2."""
    dot_idx = file_name.rfind(".")
    ext = file_name[dot_idx:].lower() if dot_idx >= 0 else ""
    declared_format = UPLOAD_EXTENSION_TO_FORMAT.get(ext)
    if declared_format is None:
        raise ApiError("UNSUPPORTED_FORMAT", 415)

    essence = _extract_mime_essence(content_type)
    if essence is not None and essence != "application/octet-stream":
        allowed = UPLOAD_FORMAT_ALLOWED_MIMES[declared_format]
        if essence not in allowed:
            raise ApiError("UNSUPPORTED_FORMAT", 415)

    return declared_format, UPLOAD_FORMAT_NORMALIZED_MIME[declared_format]


def parse_recording_declared_mime(content_type: str | None) -> str | None:
    """Validate recording Content-Type syntax per VR-02 step 1 and normalize audio aliases."""
    essence = _extract_mime_essence(content_type)
    if essence is None or essence == "application/octet-stream":
        return None
    if not _MIME_TOKEN_RE.fullmatch(essence) or not essence.startswith("audio/"):
        raise ApiError(
            "UNSUPPORTED_FORMAT",
            415,
            details={"reason": "DECLARED_TYPE_NOT_AUDIO"},
        )
    return _RECORDING_MIME_ALIASES.get(essence, essence)


_DECODER_VERSION_RE = re.compile(r"^(?:ffmpeg|ffprobe) version n?(\d+)\.(\d+)")
_VERSION_PROBE_TIMEOUT_SECONDS = 5.0
_reported_toolchain_problems: set[str] = set()


class UnsupportedToolchain(RuntimeError):
    """The installed FFmpeg/FFprobe cannot validate browser recordings (see §11 floor)."""


def parse_decoder_version(first_line: str) -> tuple[int, int] | None:
    """Parse `ffmpeg version n9.1-34-...` / `ffprobe version 8.0.1-...`; None when unparseable.

    Nightly builds report `version N-117000-g...` and cannot be ordered, so they parse to None and
    are rejected rather than assumed to be new enough.
    """
    match = _DECODER_VERSION_RE.match(first_line.strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2))


@lru_cache(maxsize=8)
def _decoder_version(path: str) -> tuple[int, int] | None:
    """Run `<binary> -version` once per path; the answer cannot change inside one process."""
    try:
        result = subprocess.run(
            [path, "-version"],
            capture_output=True,
            text=True,
            timeout=_VERSION_PROBE_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = (result.stdout or result.stderr or "").splitlines()
    return parse_decoder_version(lines[0]) if lines else None


def toolchain_problem(name: str) -> str | None:
    """Return why `name` cannot serve at the contract floor, or None when it can.

    Absence and a non-executable file refuse startup: the application cannot validate audio
    without both binaries, so a machine that lacks them is a broken deployment rather than a
    degraded one (docs/backend-design.md §11, 2026-12-11). A reported version below the floor
    refuses too. An unparseable version (`N-...` nightlies) cannot be ordered against the floor,
    so it is treated as unknown rather than assumed old.
    """
    path = shutil.which(name)
    if path is None:
        return f"{name} is not on PATH"
    if not os.access(path, os.X_OK):
        return f"{name} at {path} is not executable"
    version = _decoder_version(path)
    if version is None or version >= MIN_FFMPEG_VERSION:
        return None
    return f"{name} {version[0]}.{version[1]} at {path} is older than {MIN_FFMPEG_VERSION_TEXT}"


def assert_supported_toolchain() -> None:
    """Refuse to start unless both binaries are usable at the contract floor."""
    for name in ("ffprobe", "ffmpeg"):
        problem = toolchain_problem(name)
        if problem is not None:
            raise UnsupportedToolchain(
                f"{problem}. FFmpeg/FFprobe {MIN_FFMPEG_VERSION_TEXT} or newer is required: "
                "8.0.x decodes a valid WebM/Opus recording completely but logs 'Error parsing "
                "Opus packet header.' on stderr, and the validator rejects any error-level stderr "
                "line (docs/backend-design.md §6), so every browser recording would be rejected "
                "as 422 INVALID_AUDIO. Install FFmpeg/FFprobe 9.1 or newer, e.g. a static build "
                "placed first on PATH."
            )


def check_decoders_available() -> tuple[str, str]:
    """Resolve ffprobe and ffmpeg per call; raise 503 when missing, not executable, or too old.

    The startup refusal covers a deployment that is broken from the first second; this per-call
    check covers a binary that disappears or stops being executable while the server is running.
    """
    resolved: list[str] = []
    for name in ("ffprobe", "ffmpeg"):
        problem = toolchain_problem(name)
        if problem is not None:
            if problem not in _reported_toolchain_problems:
                _reported_toolchain_problems.add(problem)
                logger.critical("%s; audio validation is unavailable", problem)
            raise ApiError("DECODER_UNAVAILABLE", 503)
        path = shutil.which(name)
        if path is None:  # vanished between the check and the lookup
            raise ApiError("DECODER_UNAVAILABLE", 503)
        resolved.append(path)
    return resolved[0], resolved[1]


def _parse_finite_duration(raw: Any) -> float | None:
    if raw is None:
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val):
        return None
    return val


def _parse_positive_sample_rate(raw: Any) -> int | None:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        rate = int(raw)
    except (TypeError, ValueError):
        return None
    if rate <= 0:
        return None
    return rate


def probe_audio_file(
    ffprobe_path: str,
    tmp_path: Path,
    *,
    timeout_seconds: float | None = None,
) -> ProbedAudio:
    """Inspect container family, audio streams, and sample rate via ffprobe."""
    timeout = (
        timeout_seconds
        if timeout_seconds is not None
        else get_probe_timeout_seconds()
    )
    cmd = [
        ffprobe_path,
        "-v",
        "error",
        "-hide_banner",
        "-protocol_whitelist",
        "file",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(tmp_path),
    ]
    try:
        completed = subprocess.run(
            cmd,
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ApiError(
            "INVALID_AUDIO",
            422,
            details={"reason": "DECODE_TIMEOUT"},
        ) from exc
    except OSError as exc:
        raise ApiError("DECODER_UNAVAILABLE", 503) from exc

    if completed.returncode != 0:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})

    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"}) from exc

    if not isinstance(payload, dict):
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})

    fmt = payload.get("format")
    if not isinstance(fmt, dict):
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})

    container = str(fmt.get("format_name", "")).strip().lower()
    if not container:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})

    streams = payload.get("streams")
    if not isinstance(streams, list):
        streams = []

    audio_streams = [
        stream
        for stream in streams
        if isinstance(stream, dict)
        and stream.get("codec_type") == "audio"
        and not bool((stream.get("disposition") or {}).get("attached_pic"))
    ]

    sample_rate = 0
    if audio_streams:
        parsed_rate = _parse_positive_sample_rate(audio_streams[0].get("sample_rate"))
        if parsed_rate is None:
            raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})
        sample_rate = parsed_rate

    container_duration = _parse_finite_duration(fmt.get("duration"))
    return ProbedAudio(
        container=container,
        audio_stream_count=len(audio_streams),
        sample_rate=sample_rate,
        container_duration=container_duration,
    )


def _reap_process(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is None:
        proc.kill()
        proc.wait()


def decode_audio_file(
    ffmpeg_path: str,
    tmp_path: Path,
    *,
    sample_rate: int,
    timeout_seconds: float,
) -> int:
    """Strictly decode first audio stream to mono s16le in memory and return decoded byte count."""
    if sample_rate <= 0:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})

    cmd = [
        ffmpeg_path,
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-hide_banner",
        "-protocol_whitelist",
        "file",
        "-i",
        str(tmp_path),
        "-map",
        "0:a:0",
        "-vn",
        "-sn",
        "-dn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-f",
        "s16le",
        "pipe:1",
    ]
    try:
        proc = subprocess.Popen(
            cmd,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:
        raise ApiError("DECODER_UNAVAILABLE", 503) from exc

    assert proc.stdout is not None
    assert proc.stderr is not None

    decoded_bytes = 0
    stderr_buf = bytearray()
    sel = selectors.DefaultSelector()
    deadline = time.monotonic() + timeout_seconds

    try:
        stdout_fd = proc.stdout.fileno()
        stderr_fd = proc.stderr.fileno()
        os.set_blocking(stdout_fd, False)
        os.set_blocking(stderr_fd, False)
        sel.register(proc.stdout, selectors.EVENT_READ, data="stdout")
        sel.register(proc.stderr, selectors.EVENT_READ, data="stderr")

        while sel.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                _reap_process(proc)
                raise ApiError(
                    "INVALID_AUDIO", 422, details={"reason": "DECODE_TIMEOUT"}
                )

            events = sel.select(timeout=remaining)
            if not events:
                _reap_process(proc)
                raise ApiError(
                    "INVALID_AUDIO", 422, details={"reason": "DECODE_TIMEOUT"}
                )

            for key, _ in events:
                fd = key.fileobj.fileno()  # type: ignore[union-attr]
                try:
                    chunk = os.read(fd, _READ_CHUNK_BYTES)
                except BlockingIOError:
                    continue
                if not chunk:
                    sel.unregister(key.fileobj)
                    continue
                if key.data == "stdout":
                    decoded_bytes += len(chunk)
                else:
                    space_left = _MAX_STDERR_BYTES - len(stderr_buf)
                    if space_left > 0:
                        stderr_buf.extend(chunk[:space_left])

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            _reap_process(proc)
            raise ApiError("INVALID_AUDIO", 422, details={"reason": "DECODE_TIMEOUT"})
        try:
            proc.wait(timeout=remaining)
        except subprocess.TimeoutExpired as exc:
            _reap_process(proc)
            raise ApiError(
                "INVALID_AUDIO", 422, details={"reason": "DECODE_TIMEOUT"}
            ) from exc
    finally:
        sel.close()
        proc.stdout.close()
        proc.stderr.close()
        _reap_process(proc)

    stderr_text = bytes(stderr_buf).decode("utf-8", errors="replace")
    error_lines = [line.strip() for line in stderr_text.splitlines() if line.strip()]
    if proc.returncode != 0 or error_lines or decoded_bytes < 2:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "UNDECODABLE"})

    return decoded_bytes


def _log_duration_comparison(
    decoded_duration: Fraction, container_duration: float | None
) -> None:
    decoded_float = float(decoded_duration)
    if (
        container_duration is not None
        and abs(container_duration - decoded_float) > 1.0
    ):
        logger.warning(
            "Decoded duration %.6fs differs from container duration %.6fs by >1s",
            decoded_float,
            container_duration,
        )
    else:
        container_repr = (
            f"{container_duration:.6f}s" if container_duration is not None else "unknown"
        )
        logger.info(
            "Decoded duration %.6fs (container duration %s)",
            decoded_float,
            container_repr,
        )


def _write_temp_audio(data: bytes, *, suffix: str) -> Path:
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="yappify_", suffix=suffix, delete=False
        ) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write(data)
            tmp.flush()
            return tmp_path
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def validate_upload_audio(
    data: bytes,
    *,
    declared_format: DeclaredFormat,
    normalized_mime: str,
    probe_timeout_seconds: float | None = None,
    decode_timeout_seconds: float | None = None,
) -> ValidatedAudio:
    """Run VR-01 steps 5-6 on upload bytes: ffprobe match, strict decode, and (0, 60] check."""
    ffprobe_path, ffmpeg_path = check_decoders_available()
    decode_timeout = (
        decode_timeout_seconds
        if decode_timeout_seconds is not None
        else get_decode_timeout_seconds(DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS)
    )

    tmp_path = _write_temp_audio(data, suffix=f".{declared_format}")
    try:
        probed = probe_audio_file(
            ffprobe_path,
            tmp_path,
            timeout_seconds=probe_timeout_seconds,
        )
        expected_container = UPLOAD_FORMAT_CONTAINER[declared_format]
        if probed.container != expected_container:
            raise ApiError(
                "INVALID_AUDIO",
                422,
                details={"reason": "CONTENT_FORMAT_MISMATCH"},
            )
        if probed.audio_stream_count < 1:
            raise ApiError(
                "INVALID_AUDIO",
                422,
                details={"reason": "NO_AUDIO_STREAM"},
            )

        decoded_bytes = decode_audio_file(
            ffmpeg_path,
            tmp_path,
            sample_rate=probed.sample_rate,
            timeout_seconds=decode_timeout,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    duration = Fraction(decoded_bytes // 2, probed.sample_rate)
    _log_duration_comparison(duration, probed.container_duration)

    if not math.isfinite(float(duration)) or duration <= 0:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "INVALID_DURATION"})
    if duration > MAX_UPLOAD_DURATION_SECONDS:
        raise ApiError("DURATION_LIMIT", 422)

    return ValidatedAudio(
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        mime_type=normalized_mime,
        duration=duration,
    )


def validate_recording_audio(
    data: bytes,
    *,
    declared_mime: str | None = None,
    probe_timeout_seconds: float | None = None,
    decode_timeout_seconds: float | None = None,
) -> ValidatedAudio:
    """Run VR-02 steps 4-6 on recording bytes: container map, strict decode, and >= 0 duration."""
    ffprobe_path, ffmpeg_path = check_decoders_available()
    decode_timeout = (
        decode_timeout_seconds
        if decode_timeout_seconds is not None
        else get_decode_timeout_seconds(DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS)
    )

    tmp_path = _write_temp_audio(data, suffix=".bin")
    try:
        probed = probe_audio_file(
            ffprobe_path,
            tmp_path,
            timeout_seconds=probe_timeout_seconds,
        )
        derived_mime = RECORDING_CONTAINER_TO_MIME.get(probed.container)
        if derived_mime is None:
            raise ApiError(
                "INVALID_AUDIO",
                422,
                details={"reason": "UNSUPPORTED_CONTAINER"},
            )
        if probed.audio_stream_count < 1:
            raise ApiError(
                "INVALID_AUDIO",
                422,
                details={"reason": "NO_AUDIO_STREAM"},
            )

        decoded_bytes = decode_audio_file(
            ffmpeg_path,
            tmp_path,
            sample_rate=probed.sample_rate,
            timeout_seconds=decode_timeout,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    if declared_mime is not None and declared_mime != derived_mime:
        raise ApiError(
            "INVALID_AUDIO",
            422,
            details={"reason": "CONTENT_FORMAT_MISMATCH"},
        )

    duration = Fraction(decoded_bytes // 2, probed.sample_rate)
    _log_duration_comparison(duration, probed.container_duration)

    if not math.isfinite(float(duration)) or duration < 0:
        raise ApiError("INVALID_AUDIO", 422, details={"reason": "INVALID_DURATION"})

    return ValidatedAudio(
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        mime_type=derived_mime,
        duration=duration,
    )
