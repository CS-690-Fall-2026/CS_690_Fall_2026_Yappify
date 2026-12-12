"""API acceptance tests for AC-1 & AC-7 server, storage, and decoder error paths."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

from .conftest import (
    AudioFixtures,
    assert_error_response,
)


def _all_endpoint_calls(
    client: Any,
    *,
    audio_fixtures: AudioFixtures,
    clip_id: str,
    headers: dict[str, str] | None = None,
) -> list[tuple[str, Any]]:
    extra_headers = dict(headers or {})
    return [
        ("E1 GET /api/health", client.get("/api/health", headers=extra_headers)),
        ("E2 GET /api/users/me", client.get("/api/users/me", headers=extra_headers)),
        (
            "E3 POST /api/uploads",
            client.post(
                "/api/uploads",
                params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
                content=audio_fixtures.wav_5s,
                headers={"Content-Type": "audio/wav", **extra_headers},
            ),
        ),
        ("E4 GET /api/uploads/current", client.get("/api/uploads/current", headers=extra_headers)),
        ("E5 DELETE /api/uploads/current", client.delete("/api/uploads/current", headers=extra_headers)),
        (
            "E6 POST /api/recordings",
            client.post(
                "/api/recordings",
                content=audio_fixtures.webm_5s,
                headers={"Content-Type": "audio/webm", **extra_headers},
            ),
        ),
        ("E7 GET /api/recordings/current", client.get("/api/recordings/current", headers=extra_headers)),
        ("E8 GET /api/clips/{clipId}/audio", client.get(f"/api/clips/{clip_id}/audio", headers=extra_headers)),
    ]


def test_ac01_ac07_storage_failure_500_every_endpoint(
    client_factory: Any,
    db_path: Path,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (§5 E1-E8, §8a): Every endpoint E1-E8 returns 500 STORAGE_FAILED
    with the standard ErrorResponse shape when SQLite storage fails (tested via both
    corrupted YAPPIFY_DB_PATH file and YAPPIFY_TEST_MODE=1 X-Test-Fault: storage_failed).
    """
    with client_factory(db_path, env={"YAPPIFY_TEST_MODE": "1"}) as client:
        up = client.post(
            "/api/uploads",
            params={"fileName": "seed.wav", "ownershipConfirmed": "true"},
            content=audio_fixtures.wav_5s,
            headers={"Content-Type": "audio/wav"},
        )
        assert up.status_code == 201
        clip_id = up.json()["id"]

        rec = client.post(
            "/api/recordings",
            content=audio_fixtures.webm_5s,
            headers={"Content-Type": "audio/webm"},
        )
        assert rec.status_code == 201

        # Corrupt the temporary SQLite file and sidecars in-place.
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(f"{db_path}{suffix}")
            if sidecar.exists():
                sidecar.unlink()
        db_path.write_bytes(b"CORRUPTED_SQLITE_DATABASE_" * 64)

        for label, resp in _all_endpoint_calls(
            client,
            audio_fixtures=audio_fixtures,
            clip_id=clip_id,
            headers={"X-Test-Fault": "storage_failed"},
        ):
            assert_error_response(
                resp,
                status_code=500,
                code="STORAGE_FAILED",
                details=None,
            )


def test_ac01_ac07_internal_error_500_every_endpoint(
    client_factory: Any,
    db_path: Path,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (§5 E1-E8, §8a): Every endpoint E1-E8 maps unexpected exceptions
    to 500 INTERNAL_ERROR with `{error: {code, message, details: null}}`
    (triggered via YAPPIFY_TEST_MODE=1 and `X-Test-Fault: internal_error`).
    """
    with client_factory(db_path, env={"YAPPIFY_TEST_MODE": "1"}) as client:
        up = client.post(
            "/api/uploads",
            params={"fileName": "seed.wav", "ownershipConfirmed": "true"},
            content=audio_fixtures.wav_5s,
            headers={"Content-Type": "audio/wav"},
        )
        assert up.status_code == 201
        clip_id = up.json()["id"]

        for label, resp in _all_endpoint_calls(
            client,
            audio_fixtures=audio_fixtures,
            clip_id=clip_id,
            headers={"X-Test-Fault": "internal_error"},
        ):
            assert_error_response(
                resp,
                status_code=500,
                code="INTERNAL_ERROR",
                details=None,
            )


def _write_version_stub(bin_dir: Path, name: str) -> None:
    """Executable `<name>` reporting an above-floor version, so the app's startup probe passes."""
    stub = bin_dir / name
    stub.write_text(
        f'#!/bin/sh\necho "{name} version n9.1-stub Copyright (c) 2000-2026 the FFmpeg developers"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    stub.chmod(0o755)


@pytest.mark.parametrize("mode", ["missing", "non_executable"])
def test_ac01_ac07_decoder_unavailable_503(
    client_factory: Any,
    db_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    audio_fixtures: AudioFixtures,
    mode: str,
) -> None:
    """AC-1 & AC-7 (VR-01, VR-02; §4, §5 E1/E3/E6, §6): a toolchain that disappears or
    stops being executable after boot is reported as 503 DECODER_UNAVAILABLE by E1, E3,
    and E6. A toolchain absent (or unusable) at boot refuses startup instead, proven in
    backend/tests/unit/test_ffmpeg_version.py, so this test boots on a usable toolchain
    and then removes it under the running app.
    """
    fake_bin = tmp_path / f"bin_{mode}"
    fake_bin.mkdir()
    for tool in ("ffmpeg", "ffprobe"):
        _write_version_stub(fake_bin, tool)

    monkeypatch.setenv("PATH", str(fake_bin))

    with client_factory(db_path) as client:
        # Booted against a usable toolchain; now break it inside the same process.
        for tool in ("ffmpeg", "ffprobe"):
            stub = fake_bin / tool
            if mode == "missing":
                stub.unlink()
            else:
                stub.chmod(0o644)

        health = client.get("/api/health")
        assert_error_response(
            health,
            status_code=503,
            code="DECODER_UNAVAILABLE",
            details=None,
        )

        upload = client.post(
            "/api/uploads",
            params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
            content=audio_fixtures.wav_5s,
            headers={"Content-Type": "audio/wav"},
        )
        assert_error_response(
            upload,
            status_code=503,
            code="DECODER_UNAVAILABLE",
            details=None,
        )

        recording = client.post(
            "/api/recordings",
            content=audio_fixtures.webm_5s,
            headers={"Content-Type": "audio/webm"},
        )
        assert_error_response(
            recording,
            status_code=503,
            code="DECODER_UNAVAILABLE",
            details=None,
        )


def test_ac01_ac07_decode_timeout_422(
    client_factory: Any,
    db_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (VR-01 step 5; §4, §5 E3, §6): When FFmpeg decode exceeds its timeout,
    returns 422 INVALID_AUDIO with details.reason == DECODE_TIMEOUT.
    Uses PATH shadowing of `ffmpeg` (with real `ffprobe` kept) and optional
    YAPPIFY_DECODE_TIMEOUT_SECONDS=0.1 override (falls back cleanly to 30 s upload timeout).
    """
    real_ffprobe = shutil.which("ffprobe")
    assert real_ffprobe is not None, "ffprobe must be on PATH for decode timeout test"

    timeout_bin = tmp_path / "timeout_bin"
    timeout_bin.mkdir()
    (timeout_bin / "ffprobe").symlink_to(real_ffprobe)

    fake_ffmpeg = timeout_bin / "ffmpeg"
    fake_ffmpeg.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "import time\n"
        'if "-version" in sys.argv[1:]:\n'
        '    print("ffmpeg version n9.1-stub Copyright (c) 2000-2026 the FFmpeg developers")\n'
        "    sys.exit(0)\n"
        "time.sleep(35)\n",
        encoding="utf-8",
    )
    fake_ffmpeg.chmod(0o755)

    orig_path = os.environ.get("PATH", "")
    monkeypatch.setenv("PATH", f"{timeout_bin}{os.pathsep}{orig_path}")
    monkeypatch.setenv("YAPPIFY_DECODE_TIMEOUT_SECONDS", "0.1")

    with client_factory(db_path) as client:
        resp = client.post(
            "/api/uploads",
            params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
            content=audio_fixtures.wav_5s,
            headers={"Content-Type": "audio/wav"},
        )
        assert_error_response(
            resp,
            status_code=422,
            code="INVALID_AUDIO",
            details={"reason": "DECODE_TIMEOUT"},
        )
