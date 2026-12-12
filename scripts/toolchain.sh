#!/usr/bin/env bash
# Provision the FFmpeg toolchain the backend requires (docs/backend-design.md §11).
#
# Run it directly (`scripts/toolchain.sh`) or source it (`source scripts/toolchain.sh`), in which
# case it exports PATH. Either way it leaves a usable FFmpeg/FFprobe 9.1+ first on PATH:
#
#   1. a system pair at or above the floor is used as-is (no download);
#   2. a previously provisioned .toolchain/ffmpeg/bin is reused after re-checking its version;
#   3. otherwise the pinned static build is downloaded, verified against its SHA-256 and unpacked
#      into .toolchain/ffmpeg/.
#
# The archive is pinned to the same immutable BtbN autobuild tag and digest the CI workflow uses,
# so a laptop and a runner run the same bytes. Overrides: YAPPIFY_FFMPEG_URL,
# YAPPIFY_FFMPEG_SHA256 (a mirror or an offline copy), YAPPIFY_TOOLCHAIN_DIR, and
# YAPPIFY_SKIP_TOOLCHAIN=1 (skip provisioning entirely; the startup check still refuses 8.0.x).
#
# The build is GPL, as is the one CI already runs; fine for coursework, worth knowing before
# redistributing it.

set -euo pipefail

_ff_repo_root() {
  local source=${BASH_SOURCE[0]:-$0}
  cd "$(dirname "$source")/.." && pwd
}

FF_REPO_ROOT=${YAPPIFY_REPO_ROOT:-$(_ff_repo_root)}
FF_TOOLCHAIN_DIR=${YAPPIFY_TOOLCHAIN_DIR:-$FF_REPO_ROOT/.toolchain}
FF_BIN_DIR=$FF_TOOLCHAIN_DIR/ffmpeg/bin
FF_CACHE_DIR=$FF_TOOLCHAIN_DIR/cache
FF_SERIES=9.1
FF_URL=${YAPPIFY_FFMPEG_URL:-https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-12-11-12-45/ffmpeg-n9.1-34-g0cad0744d7-linux64-gpl-9.1.tar.xz}
FF_SHA256=${YAPPIFY_FFMPEG_SHA256:-81c1b1b03e15c8e5130a679a0d466069c0003b4108552790b5b9308ed3eac6c9}

_ff_die() {
  echo "[toolchain] $*" >&2
  exit 1
}

# True when `$1 -version` reports a version at or above 9.1. Reads only the first line: the
# backend's own parser (app/audio_validation.py) does the same, and both must agree.
_ff_meets_floor() {
  local line major minor
  command -v "$1" >/dev/null 2>&1 || return 1
  line=$("$1" -version 2>/dev/null | head -n 1) || true
  [[ $line =~ version\ n?([0-9]+)\.([0-9]+) ]] || return 1
  major=${BASH_REMATCH[1]}
  minor=${BASH_REMATCH[2]}
  ((major > 9 || (major == 9 && minor >= 1)))
}

_ff_pair_meets_floor() {
  local dir=$1
  _ff_meets_floor "$dir/ffmpeg" && _ff_meets_floor "$dir/ffprobe"
}

_ff_sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -- "$1" | cut -d' ' -f1
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 -- "$1" | cut -d' ' -f1
  else
    _ff_die "neither sha256sum nor shasum is available; cannot verify the FFmpeg archive"
  fi
}

_ff_provision() {
  local archive=$FF_CACHE_DIR/ffmpeg.tar.xz staging

  if [[ -f $archive ]] && [[ $(_ff_sha256_of "$archive") == "$FF_SHA256" ]]; then
    echo "[toolchain] reusing verified archive $archive"
  else
    rm -f "$archive"
    mkdir -p "$FF_CACHE_DIR"
    echo "[toolchain] downloading FFmpeg $FF_SERIES from $FF_URL"
    curl -fsSL --retry 3 --create-dirs -o "$archive" "$FF_URL" ||
      _ff_die "download failed. Set YAPPIFY_FFMPEG_URL to a mirror, or install FFmpeg/FFprobe $FF_SERIES+ yourself and put its bin first on PATH."
    if [[ $(_ff_sha256_of "$archive") != "$FF_SHA256" ]]; then
      rm -f "$archive"
      _ff_die "sha256 mismatch: $FF_URL does not match the pinned digest $FF_SHA256. Nothing was installed."
    fi
    echo "[toolchain] archive digest verified ($FF_SHA256)"
  fi

  staging=$FF_TOOLCHAIN_DIR/.ffmpeg-staging.$$
  rm -rf "$staging"
  mkdir -p "$staging"
  tar -xJf "$archive" -C "$staging" --strip-components=1 ||
    _ff_die "could not unpack $archive"
  [[ -x $staging/bin/ffmpeg && -x $staging/bin/ffprobe ]] ||
    _ff_die "archive does not contain bin/ffmpeg and bin/ffprobe; nothing was installed"
  rm -rf "$FF_TOOLCHAIN_DIR/ffmpeg"
  mv "$staging" "$FF_TOOLCHAIN_DIR/ffmpeg"
}

_ff_ensure() {
  if [[ ${YAPPIFY_SKIP_TOOLCHAIN:-0} == 1 ]]; then
    echo "[toolchain] YAPPIFY_SKIP_TOOLCHAIN=1: leaving PATH untouched"
    return 0
  fi

  if _ff_meets_floor ffmpeg && _ff_meets_floor ffprobe; then
    echo "[toolchain] using the system pair ($(ffmpeg -version | head -n 1))"
    return 0
  fi

  if _ff_pair_meets_floor "$FF_BIN_DIR"; then
    echo "[toolchain] using $FF_BIN_DIR ($("$FF_BIN_DIR/ffmpeg" -version | head -n 1))"
  else
    # A stale or half-extracted .toolchain must never shadow a good system pair, so it is
    # rebuilt rather than trusted: the floor is re-checked on every invocation.
    rm -rf "$FF_TOOLCHAIN_DIR/ffmpeg"
    _ff_provision
    _ff_pair_meets_floor "$FF_BIN_DIR" ||
      _ff_die "the provisioned pair in $FF_BIN_DIR does not report FFmpeg $FF_SERIES+"
  fi

  export PATH=$FF_BIN_DIR:$PATH
}

_ff_ensure

if [[ ${BASH_SOURCE[0]:-$0} == "$0" ]]; then
  command -v ffmpeg
  ffmpeg -version | head -n 1
  ffprobe -version | head -n 1
fi
