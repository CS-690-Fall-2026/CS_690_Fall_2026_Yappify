"""The FFmpeg floor (docs/backend-design.md §11): parsing, the 503 gate, and the startup refusal."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.audio_validation as audio_validation
from app.audio_validation import (
    UnsupportedToolchain,
    assert_supported_toolchain,
    check_decoders_available,
    parse_decoder_version,
)
from app.errors import ApiError
from app.main import create_app


def _write_stub(bin_dir: Path, name: str, version_line: str) -> None:
    """Put an executable `<name>` on a private PATH that only prints its version line."""
    script = bin_dir / name
    script.write_text(f'#!/bin/sh\necho "{version_line}"\n')
    script.chmod(0o755)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("ffmpeg version n9.1-34-g0cad0744d7 Copyright (c) 2000-2026 the FFmpeg developers", (9, 1)),
        ("ffmpeg version 8.0.1-3ubuntu2 Copyright (c) 2000-2025 the FFmpeg developers", (8, 0)),
        ("ffprobe version 7.1.1 Copyright (c) 2007-2025 the FFmpeg developers", (7, 1)),
        ("ffmpeg version 10.0 Copyright (c) 2000-2027 the FFmpeg developers", (10, 0)),
        ("ffmpeg version N-117000-gdeadbeef Copyright (c) 2000-2026 the FFmpeg developers", None),
        ("ffmpeg version git-2026-01-01-gdeadbeef Copyright (c) 2000-2026", None),
        ("", None),
        ("not ffmpeg at all", None),
    ],
)
def test_parse_decoder_version(line: str, expected: tuple[int, int] | None) -> None:
    """Real version lines parse; nightlies and junk stay unparseable rather than assumed new."""
    assert parse_decoder_version(line) == expected


def test_supported_toolchain_is_accepted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The floor itself passes, for both binaries."""
    monkeypatch.setenv("PATH", str(tmp_path))
    _write_stub(tmp_path, "ffmpeg", "ffmpeg version n9.1-34-g0cad0744d7 Copyright (c) 2000-2026")
    _write_stub(tmp_path, "ffprobe", "ffprobe version n9.1 Copyright (c) 2007-2026")

    assert check_decoders_available() == (str(tmp_path / "ffprobe"), str(tmp_path / "ffmpeg"))
    assert_supported_toolchain()


def test_older_toolchain_is_a_503_and_a_startup_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """8.0.1 is the Ubuntu 26.04 case: audio routes 503 and the lifespan refuses to start."""
    monkeypatch.setenv("PATH", str(tmp_path))
    _write_stub(tmp_path, "ffmpeg", "ffmpeg version 8.0.1-3ubuntu2 Copyright (c) 2000-2025")
    _write_stub(tmp_path, "ffprobe", "ffprobe version 8.0.1-3ubuntu2 Copyright (c) 2007-2025")

    with pytest.raises(ApiError) as unavailable:
        check_decoders_available()
    assert unavailable.value.code == "DECODER_UNAVAILABLE"
    with pytest.raises(UnsupportedToolchain, match="older than 9.1"):
        assert_supported_toolchain()


def test_unparseable_version_is_treated_as_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A nightly cannot be ordered against the floor, so it is unknown — allowed, not refused."""
    monkeypatch.setenv("PATH", str(tmp_path))
    nightly = "ffmpeg version N-117000-gdeadbeef Copyright (c) 2000-2026"
    _write_stub(tmp_path, "ffmpeg", nightly)
    _write_stub(tmp_path, "ffprobe", nightly)

    assert check_decoders_available() == (str(tmp_path / "ffprobe"), str(tmp_path / "ffmpeg"))
    assert_supported_toolchain()


def test_missing_toolchain_is_a_503_and_a_startup_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Absence refuses startup (a broken deployment, not a degraded one) and still 503s requests."""
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(ApiError) as unavailable:
        check_decoders_available()
    assert unavailable.value.code == "DECODER_UNAVAILABLE"
    with pytest.raises(UnsupportedToolchain, match="not on PATH"):
        assert_supported_toolchain()


def test_non_executable_toolchain_is_a_503_and_a_startup_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A resolved binary that is not executable is equally unusable: 503 and no startup.

    `shutil.which` skips non-executable files, so `toolchain_problem` sees a plain 0644
    binary as "not on PATH" and its "not executable" branch only fires when resolution and
    the executability check disagree (the TOCTOU window it deliberately closes).
    """
    monkeypatch.setenv("PATH", str(tmp_path))
    for name in ("ffmpeg", "ffprobe"):
        script = tmp_path / name
        script.write_text(f'#!/bin/sh\necho "{name} version n9.1"\n')
        script.chmod(0o644)
    monkeypatch.setattr(audio_validation.shutil, "which", lambda name: str(tmp_path / name))

    with pytest.raises(ApiError) as unavailable:
        check_decoders_available()
    assert unavailable.value.code == "DECODER_UNAVAILABLE"
    with pytest.raises(UnsupportedToolchain, match="not executable"):
        assert_supported_toolchain()


def test_app_refuses_to_start_without_the_binaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Starting the real application with no ffmpeg/ffprobe fails before any request is served."""
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "startup.db"))
    monkeypatch.setenv("YAPPIFY_TRANSCRIPTION_ENGINE", "off")
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)

    with pytest.raises(UnsupportedToolchain, match="not on PATH"):
        with TestClient(create_app()):
            pass


def test_app_refuses_to_start_below_the_floor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Starting the real application on 8.0.1 fails before any request is served."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_stub(bin_dir, "ffmpeg", "ffmpeg version 8.0.1-3ubuntu2 Copyright (c) 2000-2025")
    _write_stub(bin_dir, "ffprobe", "ffprobe version 8.0.1-3ubuntu2 Copyright (c) 2007-2025")
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(tmp_path / "startup.db"))
    monkeypatch.setenv("YAPPIFY_TRANSCRIPTION_ENGINE", "off")
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)

    with pytest.raises(UnsupportedToolchain, match="older than 9.1"):
        with TestClient(create_app()):
            pass
