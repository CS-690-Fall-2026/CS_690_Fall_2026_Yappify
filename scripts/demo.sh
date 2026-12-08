#!/usr/bin/env bash
# Load demo data into a running backend: one 2-second WAV upload.
set -euo pipefail
cd "$(dirname "$0")/.."
TMP="$(mktemp -d)"
backend/.venv/bin/python - "$TMP/demo.wav" <<'PY'
import math, struct, sys, wave
path = sys.argv[1]
rate, secs = 8000, 2
with wave.open(path, "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate)
    wf.writeframes(b"".join(struct.pack("<h", int(8000*math.sin(2*math.pi*440*i/rate))) for i in range(rate*secs)))
PY
curl -sS -X POST "http://127.0.0.1:8000/api/uploads?fileName=demo.wav&ownershipConfirmed=true" \
  -H "Content-Type: audio/wav" --data-binary @"$TMP/demo.wav"
echo
