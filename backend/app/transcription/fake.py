"""Deterministic, scriptable engine for automated tests (YAPPIFY_TEST_MODE=1 only; loads no model)."""

from __future__ import annotations

import array
import math
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass

from app.transcription.engine import (
    JobAbandoned,
    ShouldStop,
    TranscriptionError,
    TranscriptResult,
    check_soft_deadline,
)

FAKE_MODEL_NAME = "fake"
DEFAULT_FAKE_TEXT = "This is an automatic transcription."
SILENCE_RMS = 1e-4


@dataclass(frozen=True)
class FakeOutcome:
    """One scripted job outcome; fields mirror the test route body (docs/design/S-11-api-contract-proposal.md)."""

    text: str | None = None
    no_speech: bool = False
    language: str | None = None
    language_probability: float | None = None
    fail_with: str | None = None
    delay_seconds: float = 0.0


def _rms(pcm: bytes | bytearray) -> float:
    usable = len(pcm) - len(pcm) % 4
    if usable <= 0:
        return 0.0
    samples = array.array("f")
    samples.frombytes(bytes(memoryview(pcm)[:usable]))
    if sys.byteorder != "little":
        samples.byteswap()
    return math.sqrt(sum(s * s for s in samples) / len(samples))


class FakeEngine:
    """Consumes one scripted outcome per job; otherwise silence → no speech, sound → fixed English text."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._outcomes: deque[FakeOutcome] = deque()
        # Set when a job reaches the engine. Tests that abandon or stop a job must synchronise on
        # this, not on a status the worker writes before it starts decoding: abandoning during the
        # decode leaves the scripted outcome unconsumed for the next job.
        self.entered = threading.Event()

    @property
    def model_name(self) -> str:
        return FAKE_MODEL_NAME

    def script(self, outcomes: list[FakeOutcome]) -> None:
        with self._lock:
            self._outcomes.extend(outcomes)

    def clear(self) -> None:
        with self._lock:
            self._outcomes.clear()
        self.entered.clear()

    def _next(self) -> FakeOutcome | None:
        with self._lock:
            return self._outcomes.popleft() if self._outcomes else None

    def transcribe(self, pcm: bytes | bytearray, *, should_stop: ShouldStop, deadline: float) -> TranscriptResult:
        self.entered.set()
        outcome = self._next()
        if outcome is not None and outcome.delay_seconds > 0:
            end = time.monotonic() + outcome.delay_seconds
            while time.monotonic() < end:  # interruptible, like a real job between segments
                if should_stop():
                    raise JobAbandoned()
                time.sleep(0.02)
        check_soft_deadline(should_stop, deadline)

        if outcome is not None and outcome.fail_with:
            raise TranscriptionError(outcome.fail_with, "scripted failure")
        if outcome is not None and outcome.no_speech:
            return TranscriptResult.silent()
        if outcome is not None and outcome.text is not None:
            if not outcome.text.strip():
                return TranscriptResult.silent()
            return TranscriptResult(
                text=outcome.text,
                no_speech=False,
                language=outcome.language or "en",
                language_probability=(
                    outcome.language_probability if outcome.language_probability is not None else 0.99
                ),
            )
        if _rms(pcm) < SILENCE_RMS:
            return TranscriptResult.silent()
        return TranscriptResult(
            text=DEFAULT_FAKE_TEXT,
            no_speech=False,
            language=(outcome.language if outcome else None) or "en",
            language_probability=0.99,
        )
