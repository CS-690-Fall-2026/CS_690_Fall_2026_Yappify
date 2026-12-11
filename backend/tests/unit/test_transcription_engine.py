"""Unit tests for the S-11 engine layer (docs/design/S-11.md §4.1, §4.3, §6.5, §6.8, §6.9).

The real faster-whisper package is never imported here: a stub ``faster_whisper`` module is installed in
``sys.modules`` so model loading, caching and result mapping are tested without inference.
"""

from __future__ import annotations

import array
import sys
import time
import types
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import transcription  # noqa: E402
from app.config import Settings, load_settings  # noqa: E402
from app.transcription import engine as engine_mod  # noqa: E402
from app.transcription.engine import (  # noqa: E402
    FasterWhisperEngine,
    JobAbandoned,
    TranscriptionError,
)
from app.transcription.fake import DEFAULT_FAKE_TEXT, FakeEngine, FakeOutcome  # noqa: E402

FAR = 10**9  # a deadline that never expires


def _never() -> bool:
    return False


def _pcm(values: list[float]) -> bytes:
    data = array.array("f", values)
    if sys.byteorder != "little":
        data.byteswap()
    return data.tobytes()


SOUND = _pcm([0.3, -0.3] * 800)
SILENCE = _pcm([0.0] * 1600)


class _StubWhisperModel:
    instances: list[_StubWhisperModel] = []
    segments: list[str] = ["  Hello there. ", " General Kenobi. "]
    info = SimpleNamespace(language="en", language_probability=0.93)
    fail_on_init: Exception | None = None
    fail_on_transcribe: Exception | None = None
    segment_delay = 0.0

    def __init__(self, model: str, **kwargs: Any) -> None:
        if _StubWhisperModel.fail_on_init is not None:
            raise _StubWhisperModel.fail_on_init
        self.model = model
        self.kwargs = kwargs
        self.calls: list[dict[str, Any]] = []
        _StubWhisperModel.instances.append(self)

    def transcribe(self, audio: Any, **kwargs: Any) -> tuple[Any, Any]:
        if _StubWhisperModel.fail_on_transcribe is not None:
            raise _StubWhisperModel.fail_on_transcribe
        self.calls.append({"samples": len(audio), "dtype": str(audio.dtype), **kwargs})

        def generate() -> Any:
            for text in _StubWhisperModel.segments:
                time.sleep(_StubWhisperModel.segment_delay)
                yield SimpleNamespace(text=text)

        return generate(), _StubWhisperModel.info


@pytest.fixture()
def stub_whisper(monkeypatch: pytest.MonkeyPatch) -> type[_StubWhisperModel]:
    pytest.importorskip("numpy")  # FasterWhisperEngine uses numpy, a faster-whisper dependency
    module = types.ModuleType("faster_whisper")
    module.WhisperModel = _StubWhisperModel  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "faster_whisper", module)
    monkeypatch.setenv("YAPPIFY_ALLOW_REAL_WHISPER_IN_TESTS", "1")
    _StubWhisperModel.instances = []
    _StubWhisperModel.segments = ["  Hello there. ", " General Kenobi. "]
    _StubWhisperModel.info = SimpleNamespace(language="en", language_probability=0.93)
    _StubWhisperModel.fail_on_init = None
    _StubWhisperModel.fail_on_transcribe = None
    _StubWhisperModel.segment_delay = 0.0
    engine_mod.clear_model_cache()
    yield _StubWhisperModel
    engine_mod.clear_model_cache()


def _engine(**overrides: Any) -> FasterWhisperEngine:
    options: dict[str, Any] = {
        "model": "base",
        "device": "cpu",
        "compute_type": "int8",
        "cpu_threads": 4,
        "allow_download": False,
    }
    options.update(overrides)
    return FasterWhisperEngine(**options)


def test_ac11_model_loaded_once(stub_whisper: type[_StubWhisperModel]) -> None:
    first = _engine()
    for _ in range(3):
        first.transcribe(SOUND, should_stop=_never, deadline=FAR)
    _engine().transcribe(SOUND, should_stop=_never, deadline=FAR)  # a second engine shares the cache
    assert len(stub_whisper.instances) == 1
    model = stub_whisper.instances[0]
    assert model.model == "base"
    assert model.kwargs == {
        "device": "cpu",
        "compute_type": "int8",
        "cpu_threads": 4,
        "local_files_only": True,
    }
    assert len(model.calls) == 4
    _engine(model="small").transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert len(stub_whisper.instances) == 2  # different configuration, different model


def test_transcribe_arguments_and_result_mapping(stub_whisper: type[_StubWhisperModel]) -> None:
    result = _engine().transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert result.text == "Hello there. General Kenobi."
    assert result.no_speech is False
    assert result.language == "en" and result.language_probability == pytest.approx(0.93)
    call = stub_whisper.instances[0].calls[0]
    assert call["language"] is None and call["vad_filter"] is True and call["beam_size"] == 5
    assert call["dtype"] == "float32" and call["samples"] == 1600


def test_allow_download_disables_local_files_only(stub_whisper: type[_StubWhisperModel]) -> None:
    _engine(allow_download=True).transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert stub_whisper.instances[0].kwargs["local_files_only"] is False


def test_no_segments_is_no_speech_with_null_language(stub_whisper: type[_StubWhisperModel]) -> None:
    stub_whisper.segments = ["   ", ""]
    stub_whisper.info = SimpleNamespace(language="en", language_probability=0.566)
    result = _engine().transcribe(SILENCE, should_stop=_never, deadline=FAR)
    assert result.no_speech is True and result.text == ""
    assert result.language is None and result.language_probability is None


def test_empty_pcm_is_no_speech(stub_whisper: type[_StubWhisperModel]) -> None:
    result = _engine().transcribe(b"", should_stop=_never, deadline=FAR)
    assert result.no_speech is True
    assert stub_whisper.instances[0].calls == []


def test_model_load_failure_maps_to_engine_unavailable(stub_whisper: type[_StubWhisperModel]) -> None:
    stub_whisper.fail_on_init = RuntimeError("model files not found locally")
    with pytest.raises(TranscriptionError) as err:
        _engine().transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert err.value.code == "ENGINE_UNAVAILABLE"


def test_inference_exception_maps_to_inference_failed(stub_whisper: type[_StubWhisperModel]) -> None:
    stub_whisper.fail_on_transcribe = RuntimeError("ctranslate2 exploded")
    with pytest.raises(TranscriptionError) as err:
        _engine().transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert err.value.code == "INFERENCE_FAILED"


def test_soft_timeout_checked_between_segments(stub_whisper: type[_StubWhisperModel]) -> None:
    stub_whisper.segments = ["one", "two", "three"]
    stub_whisper.segment_delay = 0.05
    with pytest.raises(TranscriptionError) as err:
        _engine().transcribe(SOUND, should_stop=_never, deadline=time.monotonic() + 0.07)
    assert err.value.code == "TIMEOUT"


def test_stop_request_abandons_between_segments(stub_whisper: type[_StubWhisperModel]) -> None:
    calls = {"n": 0}

    def stop_after_first() -> bool:
        calls["n"] += 1
        return calls["n"] > 2

    with pytest.raises(JobAbandoned):
        _engine().transcribe(SOUND, should_stop=stop_after_first, deadline=FAR)


def test_real_model_refused_under_pytest(stub_whisper: type[_StubWhisperModel], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("YAPPIFY_ALLOW_REAL_WHISPER_IN_TESTS")
    assert engine_mod._real_inference_refused()  # pytest sets PYTEST_CURRENT_TEST
    with pytest.raises(TranscriptionError) as err:
        _engine().transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert err.value.code == "ENGINE_UNAVAILABLE"
    assert stub_whisper.instances == []


def test_missing_package_maps_to_engine_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YAPPIFY_ALLOW_REAL_WHISPER_IN_TESTS", "1")
    monkeypatch.setitem(sys.modules, "faster_whisper", None)  # makes the import raise ImportError
    engine_mod.clear_model_cache()
    with pytest.raises(TranscriptionError) as err:
        _engine().transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert err.value.code == "ENGINE_UNAVAILABLE"


# ----- fake engine ----------------------------------------------------------------------------------


def test_fake_default_text_and_silence() -> None:
    fake = FakeEngine()
    spoken = fake.transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert spoken.text == DEFAULT_FAKE_TEXT and spoken.language == "en" and not spoken.no_speech
    silent = fake.transcribe(SILENCE, should_stop=_never, deadline=FAR)
    assert silent.no_speech and silent.text == "" and silent.language is None
    assert fake.model_name == "fake"


def test_fake_scripted_outcomes_consumed_in_order() -> None:
    fake = FakeEngine()
    fake.script(
        [
            FakeOutcome(text="Bonjour.", language="fr", language_probability=0.97),
            FakeOutcome(fail_with="AUDIO_DECODE_FAILED"),
            FakeOutcome(no_speech=True),
        ]
    )
    first = fake.transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert (first.text, first.language, first.language_probability) == ("Bonjour.", "fr", 0.97)
    with pytest.raises(TranscriptionError) as err:
        fake.transcribe(SOUND, should_stop=_never, deadline=FAR)
    assert err.value.code == "AUDIO_DECODE_FAILED"
    assert fake.transcribe(SOUND, should_stop=_never, deadline=FAR).no_speech
    assert fake.transcribe(SOUND, should_stop=_never, deadline=FAR).text == DEFAULT_FAKE_TEXT


def test_fake_delay_is_interruptible() -> None:
    fake = FakeEngine()
    fake.script([FakeOutcome(delay_seconds=30)])
    started = time.monotonic()
    with pytest.raises(JobAbandoned):
        fake.transcribe(SOUND, should_stop=lambda: time.monotonic() - started > 0.1, deadline=FAR)
    assert time.monotonic() - started < 2


def test_fake_clear_drops_script() -> None:
    fake = FakeEngine()
    fake.script([FakeOutcome(fail_with="TIMEOUT")])
    fake.clear()
    assert fake.transcribe(SOUND, should_stop=_never, deadline=FAR).text == DEFAULT_FAKE_TEXT


# ----- engine selection -----------------------------------------------------------------------------


def _settings(tmp_path: Path, **overrides: Any) -> Settings:
    return replace(Settings(tmp_path / "x.db", False, 1.0, 1.0, 1.0), **overrides)


def test_engine_defaults_to_off(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("YAPPIFY_TRANSCRIPTION_ENGINE", "YAPPIFY_WHISPER_MODEL", "YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS"):
        monkeypatch.delenv(key, raising=False)
    settings = load_settings()
    assert settings.transcription_engine == "off"
    assert (settings.whisper_model, settings.whisper_device, settings.whisper_compute_type) == (
        "base", "cpu", "int8",
    )
    assert settings.whisper_cpu_threads == 4 and settings.whisper_allow_download is False
    assert settings.transcription_max_attempts == 3
    assert transcription.build_engine(_settings(tmp_path)) is None


def test_settings_parse_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YAPPIFY_TRANSCRIPTION_ENGINE", " Faster-Whisper ")
    monkeypatch.setenv("YAPPIFY_WHISPER_MODEL", "small")
    monkeypatch.setenv("YAPPIFY_WHISPER_CPU_THREADS", "2")
    monkeypatch.setenv("YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS", "-1")  # invalid → default
    monkeypatch.setenv("YAPPIFY_TRANSCRIPTION_MAX_AUDIO_SECONDS", "30")
    monkeypatch.setenv("YAPPIFY_WHISPER_ALLOW_DOWNLOAD", "1")
    settings = load_settings()
    assert settings.transcription_engine == "faster-whisper"
    assert settings.whisper_model == "small" and settings.whisper_cpu_threads == 2
    assert settings.transcription_max_attempts == 3
    assert settings.transcription_max_audio_seconds == 30.0
    assert settings.whisper_allow_download is True


def test_fake_engine_requires_test_mode(tmp_path: Path) -> None:
    assert transcription.build_engine(_settings(tmp_path, transcription_engine="fake")) is None
    built = transcription.build_engine(_settings(tmp_path, transcription_engine="fake", test_mode=True))
    assert isinstance(built, FakeEngine)


def test_faster_whisper_selected_but_missing_is_off(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(transcription, "faster_whisper_installed", lambda: False)
    assert transcription.build_engine(_settings(tmp_path, transcription_engine="faster-whisper")) is None


def test_faster_whisper_selected_and_installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(transcription, "faster_whisper_installed", lambda: True)
    built = transcription.build_engine(
        _settings(tmp_path, transcription_engine="faster-whisper", whisper_model="tiny")
    )
    assert isinstance(built, FasterWhisperEngine) and built.model_name == "tiny"


def test_unknown_engine_is_off(tmp_path: Path) -> None:
    assert transcription.build_engine(_settings(tmp_path, transcription_engine="whisper.cpp")) is None
