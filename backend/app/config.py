"""Runtime configuration and contract constants for the Yappify backend."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = (BACKEND_DIR / "data" / "yappify.db").resolve()

# Size and duration limits (docs/backend-design.md §3, §4, §6)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20,971,520 bytes (20 MiB)
MAX_RECORDING_BYTES = 50 * 1024 * 1024  # 52,428,800 bytes (50 MiB)
MAX_UPLOAD_DURATION_SECONDS = 60

# Subprocess timeout defaults (seconds)
DEFAULT_PROBE_TIMEOUT_SECONDS = 10.0
DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS = 30.0
DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS = 120.0

# Mock current user seed (docs/backend-design.md §3, OQ-12)
MOCK_USER_ID = 1
MOCK_USER_DISPLAY_NAME = "Demo User"
MOCK_USER_USERNAME = "demo_user"
MOCK_USER_CREATED_AT = "2026-12-06T00:00:00Z"

# Header authentication and pagination defaults
AUTH_USER_HEADER = "X-User-Id"
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


# Ephemeral (logged-out) like identity. Client-side only: docs/backend-design.md
# §11 (Ephemeral likes) forbids storing a like for this id. Values below 1 can never identify a
# `users` row, and the X-User-Id parser rejects anything below 1, so the guard in
# `db.create_like` is defence in depth rather than the only barrier.
DEFAULT_EPHEMERAL_USER_ID = -1
EPHEMERAL_USER_ID_ENV = "YAPPIFY_EPHEMERAL_USER_ID"


def get_ephemeral_user_id() -> int:
    """Return the client-only ephemeral user id, honoring YAPPIFY_EPHEMERAL_USER_ID."""
    raw = os.environ.get(EPHEMERAL_USER_ID_ENV, "").strip()
    if not raw:
        return DEFAULT_EPHEMERAL_USER_ID
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(
            f"{EPHEMERAL_USER_ID_ENV} must be an integer, got {raw!r}"
        ) from exc
    if value >= 1:
        raise RuntimeError(
            f"{EPHEMERAL_USER_ID_ENV} must be below 1 so it can never identify a real "
            f"user, got {value}"
        )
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


@dataclass(frozen=True)
class Settings:
    """Snapshot of environment settings resolved when an app instance is created."""

    db_path: Path
    test_mode: bool
    probe_timeout_seconds: float
    upload_decode_timeout_seconds: float
    recording_decode_timeout_seconds: float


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
    )
