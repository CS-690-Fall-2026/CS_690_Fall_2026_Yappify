"""Transcription engine protocol and the faster-whisper engine (docs/design/S-11.md §4.1, §6.5, §6.8, §6.9).

This is the only module that imports ``faster_whisper``, and it does so lazily, the first time a model
is needed, so the base install and the regression suites never import it. Engines receive decoded
16 kHz mono float32 little-endian PCM as a bytes-like object and never touch SQLite or HTTP.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16_000
BYTES_PER_SECOND = SAMPLE_RATE * 4  # float32 mono

ShouldStop = Callable[[], bool]


class TranscriptionError(Exception):
    """A job failure with a stable error code from ``db.TRANSCRIPTION_ERROR_CODES``."""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


class JobAbandoned(Exception):
    """The worker was asked to stop (shutdown or test reset); nothing may be written for the job."""


@dataclass(frozen=True)
class TranscriptResult:
    text: str
    no_speech: bool
    language: str | None
    language_probability: float | None

    @classmethod
    def silent(cls) -> TranscriptResult:
        return cls(text="", no_speech=True, language=None, language_probability=None)


class TranscriptionEngine(Protocol):
    """Turns decoded PCM into text. Implementations must be safe to call from one worker thread."""

    @property
    def model_name(self) -> str: ...

    def transcribe(self, pcm: bytes | bytearray, *, should_stop: ShouldStop, deadline: float) -> TranscriptResult:
        """Transcribe PCM. ``deadline`` is a ``time.monotonic()`` soft limit checked between segments."""
        ...


def check_soft_deadline(should_stop: ShouldStop, deadline: float) -> None:
    """Raise JobAbandoned or a TIMEOUT error. Called between units of work, never inside native code."""
    if should_stop():
        raise JobAbandoned()
    if time.monotonic() > deadline:
        raise TranscriptionError("TIMEOUT", "soft inference timeout reached")


# Process-wide model cache: one model per (name, device, compute type, threads), loaded at most once.
_MODEL_CACHE: dict[tuple[str, str, str, int], Any] = {}
_MODEL_LOCK = threading.Lock()


def _real_inference_refused() -> bool:
    """§6.9: refuse to load a real model inside pytest unless explicitly allowed."""
    return bool(os.environ.get("PYTEST_CURRENT_TEST")) and (
        os.environ.get("YAPPIFY_ALLOW_REAL_WHISPER_IN_TESTS") != "1"
    )


class FasterWhisperEngine:
    """Local faster-whisper inference: multilingual model, VAD on, language auto-detected."""

    def __init__(
        self,
        *,
        model: str,
        device: str,
        compute_type: str,
        cpu_threads: int,
        allow_download: bool,
    ) -> None:
        self._model = model
        self._device = device
        self._compute_type = compute_type
        self._cpu_threads = cpu_threads
        self._allow_download = allow_download

    @property
    def model_name(self) -> str:
        return self._model

    def _load(self) -> Any:
        if _real_inference_refused():
            raise TranscriptionError(
                "ENGINE_UNAVAILABLE",
                "real Whisper inference is disabled under pytest "
                "(set YAPPIFY_ALLOW_REAL_WHISPER_IN_TESTS=1 to allow it)",
            )
        key = (self._model, self._device, self._compute_type, self._cpu_threads)
        with _MODEL_LOCK:
            cached = _MODEL_CACHE.get(key)
            if cached is not None:
                return cached
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise TranscriptionError("ENGINE_UNAVAILABLE", "faster-whisper is not installed") from exc
            started = time.monotonic()
            try:
                model = WhisperModel(
                    self._model,
                    device=self._device,
                    compute_type=self._compute_type,
                    cpu_threads=self._cpu_threads,
                    local_files_only=not self._allow_download,
                )
            except Exception as exc:  # missing files, bad device/compute type, corrupt model
                logger.error(
                    "Could not load Whisper model %r (device=%s, compute_type=%s): %s. "
                    "Download it with scripts/download_whisper_model.py.",
                    self._model,
                    self._device,
                    self._compute_type,
                    exc,
                )
                raise TranscriptionError("ENGINE_UNAVAILABLE", str(exc)) from exc
            logger.info(
                "Loaded Whisper model %r (%s/%s) in %.2fs",
                self._model,
                self._device,
                self._compute_type,
                time.monotonic() - started,
            )
            _MODEL_CACHE[key] = model
            return model

    def transcribe(self, pcm: bytes | bytearray, *, should_stop: ShouldStop, deadline: float) -> TranscriptResult:
        model = self._load()
        check_soft_deadline(should_stop, deadline)
        if len(pcm) < 4:
            return TranscriptResult.silent()

        import numpy as np  # a faster-whisper dependency; zero-copy view of the PCM buffer

        audio = np.frombuffer(pcm, dtype="<f4")
        try:
            # Language detection and VAD run inside this call; it cannot be interrupted (soft timeout).
            segments, info = model.transcribe(audio, language=None, vad_filter=True, beam_size=5)
        except Exception as exc:
            raise TranscriptionError("INFERENCE_FAILED", str(exc)) from exc

        parts: list[str] = []
        try:
            for segment in segments:  # each step decodes one window in native code
                check_soft_deadline(should_stop, deadline)
                text = str(segment.text).strip()
                if text:
                    parts.append(text)
        except (JobAbandoned, TranscriptionError):
            raise
        except Exception as exc:
            raise TranscriptionError("INFERENCE_FAILED", str(exc)) from exc
        check_soft_deadline(should_stop, deadline)

        text = " ".join(parts).strip()
        if not text:
            # §6.8: no speech is a completed result, and the detected language is meaningless.
            return TranscriptResult.silent()
        probability = getattr(info, "language_probability", None)
        return TranscriptResult(
            text=text,
            no_speech=False,
            language=getattr(info, "language", None) or None,
            language_probability=float(probability) if probability is not None else None,
        )


def clear_model_cache() -> None:
    """Drop cached models (used by unit tests)."""
    with _MODEL_LOCK:
        _MODEL_CACHE.clear()
