"""API acceptance test for AC-1 & AC-7 persistence across a real uvicorn restart."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import httpx

from .conftest import (
    BACKEND_DIR,
    DEMO_DB_PATH,
    AudioFixtures,
    assert_valid_clip_common,
)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@contextmanager
def _running_uvicorn(db_path: Path) -> Iterator[str]:
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["YAPPIFY_DB_PATH"] = str(db_path)
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{BACKEND_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(BACKEND_DIR)
    )

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(BACKEND_DIR) if BACKEND_DIR.is_dir() else None,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 10.0
        while True:
            rc = proc.poll()
            if rc is not None:
                stdout, stderr = proc.communicate(timeout=2)
                raise AssertionError(
                    f"uvicorn exited prematurely (code {rc}):\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
                )
            try:
                resp = httpx.get(f"{base_url}/api/health", timeout=0.5)
                assert resp.status_code == 200, (
                    f"Expected /api/health 200, got {resp.status_code}: {resp.text}"
                )
                break
            except httpx.ConnectError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"uvicorn did not become ready at {base_url} within 10 s")
                time.sleep(0.1)

        yield base_url
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def test_ac01_ac07_clips_survive_uvicorn_restart(
    db_path: Path,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (INV-15; AM-01; §3, §5 E3-E8, §8a): Committed upload and recording
    clips and their exact audio bytes survive a full uvicorn process restart against
    the same temporary SQLite file (YAPPIFY_DB_PATH).
    """
    assert db_path.resolve() != DEMO_DB_PATH

    with _running_uvicorn(db_path) as base_url:
        with httpx.Client(base_url=base_url, timeout=30.0) as http:
            up_resp = http.post(
                "/api/uploads",
                params={"fileName": "persisted.wav", "ownershipConfirmed": "true"},
                content=audio_fixtures.wav_5s,
                headers={"Content-Type": "audio/wav"},
            )
            assert up_resp.status_code == 201
            upload_clip = up_resp.json()
            assert_valid_clip_common(
                upload_clip,
                source="upload",
                mime_type="audio/wav",
                byte_size=len(audio_fixtures.wav_5s),
            )

            rec_resp = http.post(
                "/api/recordings",
                content=audio_fixtures.webm_5s,
                headers={"Content-Type": "audio/webm;codecs=opus"},
            )
            assert rec_resp.status_code == 201
            recording_clip = rec_resp.json()
            assert_valid_clip_common(
                recording_clip,
                source="recording",
                mime_type="audio/webm",
                byte_size=len(audio_fixtures.webm_5s),
            )

    # Fresh uvicorn process reading the same temporary SQLite database.
    with _running_uvicorn(db_path) as base_url:
        with httpx.Client(base_url=base_url, timeout=30.0) as http:
            got_up = http.get("/api/uploads/current")
            assert got_up.status_code == 200
            assert got_up.json() == upload_clip

            got_rec = http.get("/api/recordings/current")
            assert got_rec.status_code == 200
            assert got_rec.json() == recording_clip

            got_up_audio = http.get(upload_clip["audioUrl"])
            assert got_up_audio.status_code == 200
            assert got_up_audio.headers.get("content-type") == "audio/wav"
            assert got_up_audio.content == audio_fixtures.wav_5s

            got_rec_audio = http.get(recording_clip["audioUrl"])
            assert got_rec_audio.status_code == 200
            assert got_rec_audio.headers.get("content-type") == "audio/webm"
            assert got_rec_audio.content == audio_fixtures.webm_5s
