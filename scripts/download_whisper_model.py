#!/usr/bin/env python3
"""Explicitly download a faster-whisper model for Yappify S-11 (docs/design/S-11.md §4.3, Task 28).

The backend never downloads a model at runtime: it loads with ``local_files_only=True`` unless
``YAPPIFY_WHISPER_ALLOW_DOWNLOAD=1``. Run this script once, deliberately, to fetch the model into the
standard Hugging Face cache, which is outside the repository. The backend's runtime loader reads the
same cache, so no extra configuration is needed.

Usage (from the repository root):
    backend/.venv/bin/python scripts/download_whisper_model.py --dry-run   # no network access
    backend/.venv/bin/python scripts/download_whisper_model.py             # downloads the model

Model:      --model, else $YAPPIFY_WHISPER_MODEL, else "base".
Cache:      Hugging Face's own settings ($HF_HUB_CACHE, else $HF_HOME/hub, else ~/.cache/huggingface/hub).
            The script refuses to download into a directory inside this repository.
Requires:   backend/requirements-transcription.txt installed in the interpreter that runs the script.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = "base"

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_MISSING_DEPENDENCY = 3
EXIT_UNSAFE_CACHE = 4
EXIT_DOWNLOAD_FAILED = 5


def _is_inside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download a faster-whisper model into the Hugging Face cache (outside the repo).",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("YAPPIFY_WHISPER_MODEL", "").strip() or DEFAULT_MODEL,
        help="Model size name (for example base, small) or a Hugging Face repo id. "
        "Default: $YAPPIFY_WHISPER_MODEL or 'base'.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be downloaded and whether it is already cached, without network access.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model: str = args.model

    if Path(model).expanduser().is_dir():
        print(f"'{model}' is a local model directory; nothing to download.")
        return EXIT_OK

    try:
        import huggingface_hub.constants as hf_constants
        from faster_whisper.utils import _MODELS, download_model
    except ImportError as exc:
        print(
            f"faster-whisper is not installed ({exc}). Install the optional dependencies first:\n"
            "  cd backend && .venv/bin/python -m pip install -r requirements.txt "
            "-r requirements-transcription.txt",
            file=sys.stderr,
        )
        return EXIT_MISSING_DEPENDENCY

    if model not in _MODELS and "/" not in model:
        print(
            f"Unknown model '{model}'. Use one of: {', '.join(sorted(_MODELS))}, "
            "or a Hugging Face repo id such as Systran/faster-whisper-base.",
            file=sys.stderr,
        )
        return EXIT_USAGE

    repo_id = _MODELS.get(model, model)
    cache_dir = Path(hf_constants.HF_HUB_CACHE).expanduser()
    print(f"Model:    {model}")
    print(f"Repo:     {repo_id}")
    print(f"Cache:    {cache_dir}")

    if _is_inside(cache_dir, REPO_ROOT):
        print(
            f"Refusing to use a cache inside the repository ({REPO_ROOT}). "
            "Unset HF_HUB_CACHE/HF_HOME or point them outside the repository.",
            file=sys.stderr,
        )
        return EXIT_UNSAFE_CACHE

    try:
        cached_path = download_model(model, local_files_only=True)
    except Exception:  # noqa: BLE001 - any lookup failure simply means "not cached"
        cached_path = None

    if cached_path is not None:
        print(f"Status:   already cached at {cached_path}")
        return EXIT_OK

    if args.dry_run:
        print("Status:   not cached; a real run would download it (dry run: nothing downloaded).")
        return EXIT_OK

    if os.environ.get("HF_HUB_OFFLINE", "").strip().lower() in {"1", "true", "yes", "on"}:
        print("HF_HUB_OFFLINE is set, so the download cannot run. Unset it and retry.", file=sys.stderr)
        return EXIT_DOWNLOAD_FAILED

    print("Status:   downloading ...")
    try:
        path = download_model(model, local_files_only=False)
    except Exception as exc:  # noqa: BLE001 - report any network or hub failure plainly
        print(f"Download failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_DOWNLOAD_FAILED

    print(f"Done:     {path}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
