"""S-11 restart, recovery and backfill acceptance tests (AC-11.9, AC-11.12), docs/design/S-11.md §6.3.

These start a real `uvicorn` process, so durability is exercised across actual process exits,
including a forced kill while a job is processing.
"""

from __future__ import annotations

import hashlib
import os
import socket
import sqlite3
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx

from .conftest import BACKEND_DIR, FAKE_ENV, MOCK_USER_ID, SERVICE_USERNAME

TERMINAL = {"completed", "failed"}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@contextmanager
def server(db_path: Path, env: dict[str, str] | None = None) -> Iterator[tuple[httpx.Client, subprocess.Popen[bytes]]]:
    port = _free_port()
    full_env = {k: v for k, v in os.environ.items() if not k.startswith("YAPPIFY_")}
    full_env.update({"YAPPIFY_DB_PATH": str(db_path), "PYTHONPATH": str(BACKEND_DIR)})
    full_env.update(env or {})
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(BACKEND_DIR),
        env=full_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    client = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10.0)
    try:
        deadline = time.monotonic() + 20
        while True:
            assert proc.poll() is None, f"uvicorn exited with {proc.returncode}"
            try:
                if client.get("/api/health").status_code == 200:
                    break
            except httpx.TransportError:
                pass
            assert time.monotonic() < deadline, "uvicorn did not start"
            time.sleep(0.1)
        yield client, proc
    finally:
        client.close()
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def _wait(client: httpx.Client, clip_id: str, statuses: set[str] = TERMINAL, timeout: float = 20) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last: Any = None
    while time.monotonic() < deadline:
        resp = client.get(f"/api/clips/{clip_id}/transcription", headers={"X-User-Id": MOCK_USER_ID})
        assert resp.status_code == 200, resp.text
        last = resp.json()
        if last["status"] in statuses:
            return last
        time.sleep(0.1)
    raise AssertionError(f"{clip_id} never reached {statuses}; last={last}")


def _upload(client: httpx.Client, data: bytes) -> dict[str, Any]:
    resp = client.post(
        "/api/uploads",
        params={"fileName": "speech.wav", "ownershipConfirmed": "true"},
        content=data,
        headers={"Content-Type": "audio/wav"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_ac11_completed_transcription_survives_restart(db_path, speech_wav):
    with server(db_path, FAKE_ENV) as (client, _):
        clip = _upload(client, speech_wav)
        before = _wait(client, clip["id"])
        assert before["status"] == "completed"
    with server(db_path, FAKE_ENV) as (client, _):
        after = client.get(f"/api/clips/{clip['id']}/transcription").json()
        assert after == before
    with server(db_path) as (client, _):  # engine off: stored completed results are still shown
        off = client.get(f"/api/clips/{clip['id']}/transcription").json()
        assert off["status"] == "completed" and off["text"] == before["text"]


def test_ac11_processing_job_recovered_after_kill(db_path, speech_wav):
    with server(db_path, FAKE_ENV) as (client, proc):
        assert client.post(
            "/api/test/transcription-script", json={"outcomes": [{"delaySeconds": 60}]}
        ).status_code == 204
        clip = _upload(client, speech_wav)
        _wait(client, clip["id"], {"processing"})
        proc.kill()  # crash mid-transcription
        proc.wait()
    with server(db_path, FAKE_ENV) as (client, _):
        body = _wait(client, clip["id"])
        assert body["status"] == "completed"
        assert body["attempts"] == 2
        assert client.get(clip["audioUrl"]).content == speech_wav


def test_ac11_max_attempts_marks_interrupted(db_path, speech_wav):
    env = dict(FAKE_ENV, YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS="1")
    with server(db_path, env) as (client, proc):
        client.post("/api/test/transcription-script", json={"outcomes": [{"delaySeconds": 60}]})
        clip = _upload(client, speech_wav)
        _wait(client, clip["id"], {"processing"})
        proc.kill()
        proc.wait()
    with server(db_path, env) as (client, _):
        body = _wait(client, clip["id"])
        assert body["status"] == "failed"
        assert body["error"]["code"] == "INTERRUPTED"
        assert client.get("/api/uploads/current").status_code == 200


def test_ac11_existing_clips_backfilled_with_bytes_unchanged(db_path, speech_wav, silent_wav):
    with server(db_path) as (client, _):  # transcription off: clips saved "before S-11"
        up = _upload(client, speech_wav)
        rec = client.post("/api/recordings", content=silent_wav, headers={"Content-Type": "audio/wav"}).json()
        pub = client.post(
            "/api/clips",
            headers={"X-User-Id": MOCK_USER_ID},
            data={"title": "Old clip"},
            files={"file": ("old.wav", speech_wav, "audio/wav")},
        ).json()
        for clip in (up, rec, pub):
            assert client.get(f"/api/clips/{clip['id']}/transcription").json()["status"] == "disabled"
    with sqlite3.connect(db_path) as conn:
        before = dict(conn.execute("SELECT id, sha256 FROM clips").fetchall())
        # The seeded demo fixture ships completed, so count only the clips created here.
        counted = conn.execute(
            "SELECT COUNT(*) FROM transcriptions WHERE clip_id NOT IN "
            "(SELECT c.id FROM clips c JOIN users u ON u.id = c.owner_id WHERE u.username = ?)",
            (SERVICE_USERNAME,),
        ).fetchone()[0]
        assert counted == 0

    with server(db_path, FAKE_ENV) as (client, _):
        for clip, no_speech in ((up, False), (rec, True), (pub, False)):
            body = _wait(client, clip["id"])
            assert body["status"] == "completed" and body["noSpeech"] is no_speech
        assert client.get(up["audioUrl"]).content == speech_wav
        assert client.get(rec["audioUrl"]).content == silent_wav

    with sqlite3.connect(db_path) as conn:
        after = dict(conn.execute("SELECT id, sha256 FROM clips").fetchall())
        assert after == before
        for clip_id, sha in after.items():
            row = conn.execute("SELECT audio FROM clips WHERE id = ?", (clip_id,)).fetchone()
            assert hashlib.sha256(row[0]).hexdigest() == sha
