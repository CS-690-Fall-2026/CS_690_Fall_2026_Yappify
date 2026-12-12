"""Runtime configuration and contract constants for the Yappify backend."""

from __future__ import annotations

import math
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = (BACKEND_DIR / "data" / "yappify.db").resolve()

# Size and duration limits (docs/backend-design.md §3, §4, §6)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20,971,520 bytes (20 MiB)
MAX_RECORDING_BYTES = 50 * 1024 * 1024  # 52,428,800 bytes (50 MiB)
MAX_UPLOAD_DURATION_SECONDS = 60

# FFmpeg/FFprobe floor (docs/backend-design.md §11, "FFmpeg toolchain floor"). 8.0.x decodes a valid
# WebM/Opus completely but logs `Error parsing Opus packet header.` on stderr, and the validator
# rejects any error-level stderr line — so every browser recording would be 422 on Ubuntu 26.04.
# The floor is a hard prerequisite, checked before the application serves.
MIN_FFMPEG_VERSION = (9, 1)
MIN_FFMPEG_VERSION_TEXT = ".".join(str(part) for part in MIN_FFMPEG_VERSION)

# Subprocess timeout defaults (seconds)
DEFAULT_PROBE_TIMEOUT_SECONDS = 10.0
DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS = 30.0
DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS = 120.0

# Automatic transcription (S-11, docs/design/S-11.md §4.3)
TRANSCRIPTION_ENGINES = ("off", "faster-whisper", "fake")
DEFAULT_TRANSCRIPTION_ENGINE = "off"
DEFAULT_WHISPER_MODEL = "base"
DEFAULT_WHISPER_DEVICE = "cpu"
DEFAULT_WHISPER_COMPUTE_TYPE = "int8"
DEFAULT_WHISPER_CPU_THREADS = 4
DEFAULT_TRANSCRIPTION_MAX_AUDIO_SECONDS = 600.0
DEFAULT_TRANSCRIPTION_DECODE_TIMEOUT_SECONDS = 120.0
DEFAULT_TRANSCRIPTION_TIMEOUT_SECONDS = 300.0
DEFAULT_TRANSCRIPTION_MAX_ATTEMPTS = 3

# Identity is a UUIDv7 string (docs/backend-design.md §11). Seed rows use fixed UUIDs so
# `/api/users/me` and the demo content stay predictable across machines and resets.
MOCK_USER_ID = "0193b7c1-0001-7000-8000-000000000001"

# Fixed identity of the seeded `yappify` service account that owns the demo fixture. Its clip is
# authored content, so the transcription worker never queues it (see db.backfill_transcriptions).
SERVICE_USER_ID = "0193b7c1-0001-7000-8000-000000000002"
MOCK_USER_DISPLAY_NAME = "Demo User"
MOCK_USER_USERNAME = "demo_user"
MOCK_USER_CREATED_AT = "2026-12-06T00:00:00Z"

# The logged-out sentinel. Never stored: the header parser rejects it, `users` ids are
# generated UUIDv7 values, and `ensure_like` refuses it as defence in depth.
EPHEMERAL_USER_ID = "00000000-0000-0000-0000-000000000000"

# Header authentication and pagination defaults
AUTH_USER_HEADER = "X-User-Id"
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


# Ephemeral (logged-out) like identity. Client-side only: docs/backend-design.md
# §11 (Ephemeral likes) forbids storing a like for this id. The nil UUID can never be a
# `users` row (ids are generated UUIDv7 values), and the X-User-Id parser rejects it, so the
# guard in `db.ensure_like` is defence in depth rather than the only barrier.
DEFAULT_EPHEMERAL_USER_ID = EPHEMERAL_USER_ID
EPHEMERAL_USER_ID_ENV = "YAPPIFY_EPHEMERAL_USER_ID"


def get_ephemeral_user_id() -> str:
    """Return the client-only ephemeral user id, honoring YAPPIFY_EPHEMERAL_USER_ID."""
    raw = os.environ.get(EPHEMERAL_USER_ID_ENV, "").strip()
    if not raw:
        return DEFAULT_EPHEMERAL_USER_ID
    try:
        value = str(uuid.UUID(raw))
    except ValueError as exc:
        raise RuntimeError(
            f"{EPHEMERAL_USER_ID_ENV} must be a UUID, got {raw!r}"
        ) from exc
    return value


def get_db_path() -> Path:
    """Resolve the SQLite database path from YAPPIFY_DB_PATH or the default location."""
    raw = os.environ.get("YAPPIFY_DB_PATH", "").strip()
    if raw:
        return Path(raw).expanduser().resolve()
    return DEFAULT_DB_PATH


def is_test_mode() -> bool:
    """Return True only when YAPPIFY_TEST_MODE=1 is explicitly set."""
    return os.environ.get("YAPPIFY_TEST_MODE") == "1"


def _parse_positive_float(env_name: str, default: float) -> float:
    """Parse a positive finite float environment override, falling back to default."""
    raw = os.environ.get(env_name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    if not math.isfinite(value) or value <= 0:
        return default
    return value


def get_probe_timeout_seconds() -> float:
    """Return the FFprobe timeout in seconds, honoring YAPPIFY_PROBE_TIMEOUT_SECONDS."""
    return _parse_positive_float(
        "YAPPIFY_PROBE_TIMEOUT_SECONDS",
        DEFAULT_PROBE_TIMEOUT_SECONDS,
    )


def get_decode_timeout_seconds(default: float) -> float:
    """Return the FFmpeg decode timeout in seconds, honoring YAPPIFY_DECODE_TIMEOUT_SECONDS."""
    return _parse_positive_float("YAPPIFY_DECODE_TIMEOUT_SECONDS", default)


def _parse_positive_int(env_name: str, default: int) -> int:
    """Parse a positive integer environment override, falling back to default."""
    raw = os.environ.get(env_name, "").strip()
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value > 0 else default


def _env_text(env_name: str, default: str) -> str:
    return os.environ.get(env_name, "").strip() or default


def get_transcription_engine() -> str:
    """Return the configured engine name (lower-cased); unknown values are handled by the service."""
    return _env_text("YAPPIFY_TRANSCRIPTION_ENGINE", DEFAULT_TRANSCRIPTION_ENGINE).lower()


@dataclass(frozen=True)
class Settings:
    """Snapshot of environment settings resolved when an app instance is created."""

    db_path: Path
    test_mode: bool
    probe_timeout_seconds: float
    upload_decode_timeout_seconds: float
    recording_decode_timeout_seconds: float
    # S-11 transcription settings; defaults keep transcription off.
    transcription_engine: str = DEFAULT_TRANSCRIPTION_ENGINE
    whisper_model: str = DEFAULT_WHISPER_MODEL
    whisper_device: str = DEFAULT_WHISPER_DEVICE
    whisper_compute_type: str = DEFAULT_WHISPER_COMPUTE_TYPE
    whisper_cpu_threads: int = DEFAULT_WHISPER_CPU_THREADS
    whisper_allow_download: bool = False
    transcription_max_audio_seconds: float = DEFAULT_TRANSCRIPTION_MAX_AUDIO_SECONDS
    transcription_decode_timeout_seconds: float = DEFAULT_TRANSCRIPTION_DECODE_TIMEOUT_SECONDS
    transcription_timeout_seconds: float = DEFAULT_TRANSCRIPTION_TIMEOUT_SECONDS
    transcription_max_attempts: int = DEFAULT_TRANSCRIPTION_MAX_ATTEMPTS


def load_settings() -> Settings:
    """Load backend settings from the current process environment."""
    return Settings(
        db_path=get_db_path(),
        test_mode=is_test_mode(),
        probe_timeout_seconds=get_probe_timeout_seconds(),
        upload_decode_timeout_seconds=get_decode_timeout_seconds(
            DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS
        ),
        recording_decode_timeout_seconds=get_decode_timeout_seconds(
            DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS
        ),
        transcription_engine=get_transcription_engine(),
        whisper_model=_env_text("YAPPIFY_WHISPER_MODEL", DEFAULT_WHISPER_MODEL),
        whisper_device=_env_text("YAPPIFY_WHISPER_DEVICE", DEFAULT_WHISPER_DEVICE),
        whisper_compute_type=_env_text("YAPPIFY_WHISPER_COMPUTE_TYPE", DEFAULT_WHISPER_COMPUTE_TYPE),
        whisper_cpu_threads=_parse_positive_int(
            "YAPPIFY_WHISPER_CPU_THREADS", DEFAULT_WHISPER_CPU_THREADS
        ),
        whisper_allow_download=os.environ.get("YAPPIFY_WHISPER_ALLOW_DOWNLOAD") == "1",
        transcription_max_audio_seconds=_parse_positive_float(
            "YAPPIFY_TRANSCRIPTION_MAX_AUDIO_SECONDS", DEFAULT_TRANSCRIPTION_MAX_AUDIO_SECONDS
        ),
        transcription_decode_timeout_seconds=_parse_positive_float(
            "YAPPIFY_TRANSCRIPTION_DECODE_TIMEOUT_SECONDS",
            DEFAULT_TRANSCRIPTION_DECODE_TIMEOUT_SECONDS,
        ),
        transcription_timeout_seconds=_parse_positive_float(
            "YAPPIFY_TRANSCRIPTION_TIMEOUT_SECONDS", DEFAULT_TRANSCRIPTION_TIMEOUT_SECONDS
        ),
        transcription_max_attempts=_parse_positive_int(
            "YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS", DEFAULT_TRANSCRIPTION_MAX_ATTEMPTS
        ),
    )
