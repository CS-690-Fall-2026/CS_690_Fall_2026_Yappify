# S-11 — faster-whisper Dependency Verification (Task 28)

> **Status: verified on 2026-12-11 for Python 3.13.2 on macOS 15.4.1 arm64 only.**
> The optional transcription dependencies install, import, and pass `pip check` alongside the base
> backend. The Whisper model has **not** been downloaded, and no Whisper inference has run.
> No transcription code exists yet.

Design: `docs/design/S-11.md` §4.3–§4.4. Pins: `backend/requirements-transcription.txt`. Download script:
`scripts/download_whisper_model.py`.

## 1. Environment

| Item | Value |
|---|---|
| Interpreter | `backend/.venv`, CPython 3.13.2 (Homebrew), arm64 |
| OS | macOS 15.4.1 (build 24E263) |
| pip | 25.0 |
| Base pins | `backend/requirements.txt`, unchanged (its header names Python 3.14.10, the Linux team environment) |

## 2. Installed versions

Resolved with `backend/requirements.txt` as constraints, so no base package could be upgraded. The
before/after `pip freeze` comparison added exactly these 17 packages and changed or removed none.

| Package | Version | Role | Wheel |
|---|---|---|---|
| faster-whisper | 1.2.1 | Direct dependency | `py3-none-any` |
| ctranslate2 | 4.9.2 | Inference runtime | `cp313-macosx_11_0_arm64` |
| onnxruntime | 1.32.0 | Silero VAD (silence filter) | `cp313-macosx_14_0_arm64` |
| av (PyAV) | 19.0.2 | Required by faster-whisper; **not used by Yappify** | `cp312-abi3-macosx_14_0_arm64` |
| tokenizers | 0.23.3 | Whisper tokenizer | `cp310-abi3-macosx_11_0_arm64` |
| huggingface_hub | 2.7.0 | Model download and cache | `py3-none-any` |
| tqdm | 4.70.1 | Progress bars | `py3-none-any` |
| numpy | 2.5.5 | Audio arrays | `cp313-macosx_14_0_arm64` |
| filelock, flatbuffers, fsspec, hf-xet, httpcore2, httpx2, protobuf, PyYAML, truststore | 4.5.0, 25.12.19, 2026.9.0, 1.8.2, 2.18.1, 2.18.1, 7.37.0, 6.0.4, 0.10.5 | Transitive | prebuilt wheels |

Nothing was compiled from source. The packages take about 205 MB in `site-packages`; the largest are
onnxruntime (85 MB), av (46 MB), and numpy (34 MB).

## 3. Compatibility findings

| Check | Result |
|---|---|
| `pip check` | No broken requirements |
| Combined resolution (`pip install --dry-run -r requirements.txt -r requirements-transcription.txt`) | Nothing to install; the venv equals the two pin files exactly |
| Imports: `faster_whisper`, `ctranslate2`, `onnxruntime`, `av`, `tokenizers`, `huggingface_hub`, `numpy`, `tqdm` | All succeed with the versions above |
| Import time of the set | 16.4 s cold (first import, bytecode compilation), 0.48 s warm. This supports importing faster-whisper lazily inside the engine loader, never at app startup. |
| CTranslate2 CPU compute types | `float32`, `int8`, `int8_float32`. **`int8` is supported on CPU.** |
| CTranslate2 CUDA devices | 0, as expected on macOS; there is no Metal backend |
| onnxruntime providers | `CoreMLExecutionProvider`, `AzureExecutionProvider`, `CPUExecutionProvider`. faster-whisper's VAD explicitly uses `CPUExecutionProvider`. |
| Bundled Silero VAD (`silero_vad_v6.onnx`, ships inside the package; no download) | Runs. `get_speech_timestamps` on 3 s of digital silence returns `[]`, which supports the planned no-speech handling (S-11 §6.8). |
| huggingface-hub 2.x API used by `faster_whisper.utils.download_model` | Compatible. It calls `snapshot_download(repo_id, local_files_only=…, allow_patterns=…, tqdm_class=…, revision=…, cache_dir=…/local_dir=…)` and maps its `use_auth_token` argument to `token=`. Every keyword is accepted by huggingface_hub 2.7.0. |
| Offline model load (`WhisperModel("base", device="cpu", compute_type="int8", local_files_only=True)` with `HF_HUB_OFFLINE=1`, model not cached) | Fails at once with `LocalEntryNotFoundError` and makes no network access. Task 31 maps this to the `ENGINE_UNAVAILABLE` job failure (S-11 §8, edge case 4). |
| Model repository for `base` | `Systran/faster-whisper-base` (from `faster_whisper.utils._MODELS`) |
| Existing validation | `backend/app` imports none of `faster_whisper`, `ctranslate2`, or `av`; `app/audio_validation.py` still uses the FFmpeg/FFprobe command-line tools |

**Not verified:** actual Whisper inference. `int8` support is confirmed at the CTranslate2 level only;
running `WhisperModel.transcribe` needs the model, whose download has not been approved. It is covered
by the manual verification in Task 35 (S-11 §9.3).

## 4. Base install without transcription (decision 2)

A throwaway venv outside the repository (`mktemp -d /tmp/yappify-base-venv.XXXX`, deleted afterwards) was
created with only `backend/requirements.txt`:

| Check | Result |
|---|---|
| `faster_whisper` / `av` importable | No / No |
| `pip check` | No broken requirements |
| `cd backend && <base-venv>/bin/python -m pytest -q` | 82 passed |
| `<base-venv>/bin/python -m pytest tests/api -q` | 75 passed (includes the real `uvicorn` restart test) |
| `scripts/download_whisper_model.py --dry-run` | Exits 3 with install instructions |

## 5. Download script (`scripts/download_whisper_model.py`)

- Model: `--model`, else `$YAPPIFY_WHISPER_MODEL`, else `base`. Accepts faster-whisper size names, a
  Hugging Face repo id, or an existing local directory (nothing to download).
- Cache: Hugging Face's own settings (`$HF_HUB_CACHE`, else `$HF_HOME/hub`, else
  `~/.cache/huggingface/hub`), which are outside the repository by default. The backend loader will read
  the same cache, so the script needs no new Yappify setting. It refuses a cache inside the repository.
- `--dry-run` reports whether the model is already cached and contacts no server.
- Exit codes: 0 ok, 2 unknown model, 3 faster-whisper not installed, 4 cache inside the repository,
  5 download failed or `HF_HUB_OFFLINE` set.

Exercised without downloading (all with `HF_HUB_OFFLINE=1`, or with faster-whisper absent):

| Case | Exit | Output |
|---|---|---|
| `--dry-run` (default `base`) | 0 | `Systran/faster-whisper-base`, `~/.cache/huggingface/hub`, "not cached" |
| `YAPPIFY_WHISPER_MODEL=small --dry-run` | 0 | `Systran/faster-whisper-small` |
| `--model nonsense --dry-run` | 2 | Lists valid names |
| `HF_HUB_CACHE=<repo>/backend/data/hfcache --dry-run` | 4 | Refuses |
| Real run with `HF_HUB_OFFLINE=1` | 5 | Refuses to download |
| `--model /tmp` (a directory) | 0 | Nothing to download |
| System `python3` without faster-whisper | 3 | Install instructions |

After all runs, `~/.cache/huggingface/hub` contained 0 Whisper entries, and `backend/data/` contained only
`yappify.db`.

## 6. Commands

```bash
# Install the optional dependencies (on top of the base set)
cd backend && .venv/bin/python -m pip install -r requirements.txt -r requirements-transcription.txt

# Check
backend/.venv/bin/python -m pip check
backend/.venv/bin/python -c "import ctranslate2; print(ctranslate2.get_supported_compute_types('cpu'))"

# Model (explicit; not run in Task 28)
backend/.venv/bin/python scripts/download_whisper_model.py --dry-run
backend/.venv/bin/python scripts/download_whisper_model.py          # downloads base (about 145 MB)
```

The install was originally performed as
`backend/.venv/bin/python -m pip install "faster-whisper==1.2.1" -c backend/requirements.txt`, and the pins
were taken from the resulting `pip freeze`.

## 7. Remaining risks

1. **Platforms other than this one are unverified.** Python 3.14 on Linux x86_64 (the `requirements.txt`
   header) has wheels for every package according to PyPI, but was not installed. onnxruntime 1.32.0 has
   **no Intel-Mac wheel**, so an Intel Mac would need an older onnxruntime pin.
2. **The Python version is inconsistent.** `backend/requirements.txt` and `AGENTS.md` name Python 3.14,
   while this `backend/.venv` is 3.13.2. Both are supported by these pins, but each environment needs its
   own verification.
3. **No inference has run.** Model download, load time, memory, and transcription quality are unmeasured
   until Task 35.
4. **Maintenance.** faster-whisper's latest release (1.2.1) is from 2025-10-31. Its compatibility with
   huggingface_hub 2.7.0 holds for the calls checked here, but a future hub release could break
   `download_model`; the exact pins prevent silent drift.
5. **Footprint.** About 205 MB of packages, plus about 145 MB for the `base` model, and a 16 s cold
   import.
6. **Unused PyAV.** It ships its own FFmpeg libraries (libavcodec 63.1.102) inside the venv. They are
   unused by Yappify but must be kept in mind when reasoning about which FFmpeg is in use. Validation and
   the planned transcription decode use the `ffmpeg`/`ffprobe` binaries on `PATH`.
7. **Setup docs not updated yet.** `README.md` and `AGENTS.md` (protected) do not mention the optional
   install yet; that is planned for Task 35, subject to approval.

## Task 35 update (2026-12-11)

- `requirements-transcription.txt` gained platform markers. A `pip install --dry-run --only-binary=:all:`
  check per target resolved prebuilt wheels for Windows x86_64 and Linux x86_64/aarch64 (CPython 3.13
  and 3.14), macOS arm64 (3.13, 3.14) and Intel macOS (3.13, with `onnxruntime==1.23.2`). Intel macOS
  on CPython 3.14 cannot be supported (no onnxruntime wheel). Only macOS arm64 / CPython 3.13.2 was
  actually installed and run.
- Real end-to-end results and the SQLite 3.51.0 deadlock fix: `docs/evidence/s11-manual-verification.md`.
- The transcription decoder drains FFmpeg pipes with threads, so it does not depend on `selectors` on
  pipes. The existing upload validation (`app/audio_validation.py`, unchanged) does use `selectors` on
  pipes, which does not work on Windows; that limitation predates S-11.
