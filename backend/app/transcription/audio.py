"""Bounded decoding of stored clip bytes to 16 kHz mono float32 PCM (docs/design/S-11.md §6.4, §6.5).

Uses the ``ffmpeg`` command line, as ``app/audio_validation.py`` does, never PyAV or
``faster_whisper.decode_audio``: a crash while decoding stays in the subprocess. Pipes are drained by
threads rather than ``selectors`` so the decoder also works on Windows. The stored audio is only read.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from app.transcription.engine import BYTES_PER_SECOND, SAMPLE_RATE, JobAbandoned, ShouldStop, TranscriptionError

_READ_CHUNK_BYTES = 65_536
_MAX_STDERR_BYTES = 16 * 1024
_WATCH_INTERVAL_SECONDS = 0.05


def max_pcm_bytes(max_seconds: float) -> int:
    """The decoded-audio memory bound: max_seconds × 64,000 bytes."""
    return int(max_seconds * BYTES_PER_SECOND)


def _write_temp(data: bytes) -> Path:
    fd, name = tempfile.mkstemp(prefix="yappify_tx_")
    path = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path


def decode_to_pcm(
    audio: bytes,
    *,
    max_seconds: float,
    timeout_seconds: float,
    should_stop: ShouldStop,
) -> bytearray:
    """Decode audio to f32le PCM, holding at most ``max_pcm_bytes(max_seconds)`` plus one read buffer.

    Raises TranscriptionError(AUDIO_TOO_LONG) past the cap, TranscriptionError(AUDIO_DECODE_FAILED) on
    a decoder error, missing ffmpeg, or the hard decode timeout, and JobAbandoned when asked to stop.
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise TranscriptionError("AUDIO_DECODE_FAILED", "ffmpeg is not on PATH")

    cap = max_pcm_bytes(max_seconds)
    tmp_path = _write_temp(audio)
    cmd = [
        ffmpeg,
        "-v", "error",
        "-nostdin",
        "-hide_banner",
        "-protocol_whitelist", "file",
        "-i", str(tmp_path),
        "-map", "0:a:0",
        "-vn", "-sn", "-dn",
        # One second of slack past the cap, so an over-long stream is detected rather than truncated.
        "-t", f"{max_seconds + 1:.3f}",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "f32le",
        "pipe:1",
    ]
    try:
        try:
            proc = subprocess.Popen(
                cmd,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise TranscriptionError("AUDIO_DECODE_FAILED", f"could not start ffmpeg: {exc}") from exc
        try:
            return _collect(proc, cap=cap, timeout_seconds=timeout_seconds, should_stop=should_stop)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    stream.close()
    finally:
        tmp_path.unlink(missing_ok=True)


def _collect(
    proc: subprocess.Popen[bytes],
    *,
    cap: int,
    timeout_seconds: float,
    should_stop: ShouldStop,
) -> bytearray:
    assert proc.stdout is not None and proc.stderr is not None
    stderr_buf = bytearray()
    reason: list[str] = []  # set by the watcher before it kills the process
    done = threading.Event()

    def drain_stderr() -> None:
        assert proc.stderr is not None
        for chunk in iter(lambda: proc.stderr.read(4096), b""):  # type: ignore[union-attr]
            if len(stderr_buf) < _MAX_STDERR_BYTES:
                stderr_buf.extend(chunk[: _MAX_STDERR_BYTES - len(stderr_buf)])

    def watch() -> None:
        deadline = time.monotonic() + timeout_seconds
        while not done.wait(_WATCH_INTERVAL_SECONDS):
            if proc.poll() is not None:
                return
            if should_stop():
                reason.append("stop")
            elif time.monotonic() > deadline:
                reason.append("timeout")
            else:
                continue
            proc.kill()
            return

    stderr_thread = threading.Thread(target=drain_stderr, name="yappify-tx-stderr", daemon=True)
    watcher = threading.Thread(target=watch, name="yappify-tx-watch", daemon=True)
    stderr_thread.start()
    watcher.start()

    pcm = bytearray()
    too_long = False
    try:
        while True:
            chunk = proc.stdout.read(_READ_CHUNK_BYTES)
            if not chunk:
                break
            if len(pcm) + len(chunk) > cap:
                too_long = True
                proc.kill()
                break
            pcm.extend(chunk)
        proc.wait()
    finally:
        done.set()
        watcher.join()
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        stderr_thread.join(timeout=5)

    if reason and reason[0] == "stop":
        raise JobAbandoned()
    if too_long:
        raise TranscriptionError("AUDIO_TOO_LONG", f"decoded audio exceeds {cap} bytes")
    if reason and reason[0] == "timeout":
        raise TranscriptionError("AUDIO_DECODE_FAILED", f"ffmpeg decode exceeded {timeout_seconds}s")
    if proc.returncode != 0:
        detail = stderr_buf.decode("utf-8", errors="replace").strip()[:500]
        raise TranscriptionError("AUDIO_DECODE_FAILED", f"ffmpeg exited {proc.returncode}: {detail}")
    if len(pcm) % 4:
        del pcm[len(pcm) - len(pcm) % 4 :]
    return pcm
