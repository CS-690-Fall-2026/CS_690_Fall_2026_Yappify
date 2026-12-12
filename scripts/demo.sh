#!/usr/bin/env bash
# Load demo data into a running backend: one 2-second WAV upload.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=scripts/toolchain.sh
source scripts/toolchain.sh
TMP="$(mktemp -d)"
backend/.venv/bin/python - "$TMP/demo.wav" <<'PY'
import math, struct, sys, wave
path = sys.argv[1]
rate, secs = 8000, 2
with wave.open(path, "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate)
    wf.writeframes(b"".join(struct.pack("<h", int(8000*math.sin(2*math.pi*440*i/rate))) for i in range(rate*secs)))
PY
# Identity is a UUIDv7 (docs/backend-design.md §11); read the seed id instead of hardcoding it.
USER_ID="$(PYTHONPATH=backend backend/.venv/bin/python -c 'from app.config import MOCK_USER_ID; print(MOCK_USER_ID)')"

curl -sS -X POST "http://127.0.0.1:8000/api/clips" \
  -H "X-User-Id: $USER_ID" \
  -F "title=Demo clip" \
  -F "description=Loaded by make demo #demo" \
  -F "file=@$TMP/demo.wav;type=audio/wav"
echo
