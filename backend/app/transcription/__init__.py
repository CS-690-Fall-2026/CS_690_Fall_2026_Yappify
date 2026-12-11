"""S-11 automatic transcription: engine selection (docs/design/S-11.md §4.3)."""

from __future__ import annotations

import importlib.util
import logging

from app.config import Settings
from app.transcription.engine import FasterWhisperEngine, TranscriptionEngine
from app.transcription.fake import FakeEngine

logger = logging.getLogger(__name__)


def faster_whisper_installed() -> bool:
    """Check for the optional package without importing it (the import is slow and loads native code)."""
    return importlib.util.find_spec("faster_whisper") is not None


def build_engine(settings: Settings) -> TranscriptionEngine | None:
    """Return the configured engine, or None when transcription is off or cannot run."""
    name = settings.transcription_engine
    if name == "off":
        return None
    if name == "fake":
        if settings.test_mode:
            return FakeEngine()
        logger.error("YAPPIFY_TRANSCRIPTION_ENGINE=fake requires YAPPIFY_TEST_MODE=1; transcription is off.")
        return None
    if name == "faster-whisper":
        if not faster_whisper_installed():
            logger.error(
                "YAPPIFY_TRANSCRIPTION_ENGINE=faster-whisper but faster-whisper is not installed "
                "(pip install -r requirements-transcription.txt); transcription is off."
            )
            return None
        return FasterWhisperEngine(
            model=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
            cpu_threads=settings.whisper_cpu_threads,
            allow_download=settings.whisper_allow_download,
        )
    logger.error("Unknown YAPPIFY_TRANSCRIPTION_ENGINE=%r; transcription is off.", name)
    return None
