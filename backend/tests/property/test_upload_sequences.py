"""Property-based tests for upload request sequences (INV-02..05, INV-07, INV-09..13)."""

from __future__ import annotations

import io
import math
import os
import struct
import sys
import tempfile
import wave
from pathlib import Path
from typing import Literal

from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db  # noqa: E402
from app.main import create_app  # noqa: E402


def _make_wav(*, duration_seconds: float, sample_rate: int = 8_000) -> bytes:
    num_samples = round(duration_seconds * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        period = min(sample_rate, num_samples)
        one_sec = bytearray(period * 2)
        for i in range(period):
            val = int(8_000 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))
            struct.pack_into("<h", one_sec, i * 2, val)
        full, rem = divmod(num_samples, period)
        wf.writeframesraw(bytes(one_sec) * full + bytes(one_sec[: rem * 2]))
    return buf.getvalue()


_VALID_WAV_1S = _make_wav(duration_seconds=1.0)
_VALID_WAV_2S = _make_wav(duration_seconds=2.0)
_OVER_WAV_61S = _make_wav(duration_seconds=61.0)

ActionKind = Literal[
    "valid_1s",
    "valid_2s",
    "unconfirmed",
    "bad_format",
    "empty",
    "corrupt",
    "over_duration",
    "delete",
]


@settings(max_examples=12, deadline=None)
@given(
    actions=st.lists(
        st.sampled_from(
            [
                "valid_1s",
                "valid_2s",
                "unconfirmed",
                "bad_format",
                "empty",
                "corrupt",
                "over_duration",
                "delete",
            ]
        ),
        min_size=1,
        max_size=10,
    )
)
def test_upload_sequence_invariants(actions: list[ActionKind]) -> None:
    """Random valid/invalid upload and delete sequences preserve upload & recording invariants."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "prop.db"
        prev_db = os.environ.get("YAPPIFY_DB_PATH")
        os.environ["YAPPIFY_DB_PATH"] = str(db_path)
        try:
            app = create_app()
            # Pre-seed a recording slot to verify upload actions never disturb it (INV-03).
            seeded_rec = db.replace_clip(
                db_path,
                source="recording",
                mime_type="audio/webm",
                original_filename=None,
                duration_seconds=3.5,
                audio=b"SEEDED_RECORDING",
            )
            last_upload_id = 0

            with TestClient(app) as client:
                for idx, action in enumerate(actions):
                    before = db.get_current_clip(db_path, source="upload")

                    if action in ("valid_1s", "valid_2s"):
                        payload = _VALID_WAV_1S if action == "valid_1s" else _VALID_WAV_2S
                        resp = client.post(
                            "/api/uploads",
                            params={
                                "fileName": f"clip_{idx}.wav",
                                "ownershipConfirmed": "true",
                            },
                            content=payload,
                            headers={"Content-Type": "audio/wav"},
                        )
                        assert resp.status_code == 201
                        body = resp.json()
                        numeric_id = int(body["id"].split("-", 1)[1])
                        # INV-11: successful upload replaces previous with strictly greater id
                        assert numeric_id > last_upload_id
                        last_upload_id = numeric_id
                        # INV-09: every clip stays unpublished
                        assert body["status"] == "unpublished"
                        # INV-04: normalized MIME stored
                        assert body["mimeType"] == "audio/wav"
                        # INV-05: upload duration strictly in (0, 60]
                        assert 0 < body["durationSeconds"] <= 60.0
                        # INV-13: non-blank upload filename preserved
                        assert body["fileName"] == f"clip_{idx}.wav"

                    elif action == "unconfirmed":
                        resp = client.post(
                            "/api/uploads",
                            params={
                                "fileName": "unconfirmed.wav",
                                "ownershipConfirmed": "false",
                            },
                            content=_VALID_WAV_1S,
                            headers={"Content-Type": "audio/wav"},
                        )
                        # INV-12: unconfirmed upload never stored (422 OWNERSHIP_NOT_CONFIRMED)
                        assert resp.status_code == 422
                        assert resp.json()["error"]["code"] == "OWNERSHIP_NOT_CONFIRMED"
                        # INV-10: rejected upload leaves current upload unchanged
                        assert db.get_current_clip(db_path, source="upload") == before

                    elif action == "bad_format":
                        resp = client.post(
                            "/api/uploads",
                            params={
                                "fileName": "bad.ogg",
                                "ownershipConfirmed": "true",
                            },
                            content=_VALID_WAV_1S,
                            headers={"Content-Type": "audio/ogg"},
                        )
                        # INV-04: non-MP3/WAV/M4A format rejected
                        assert resp.status_code == 415
                        assert resp.json()["error"]["code"] == "UNSUPPORTED_FORMAT"
                        # INV-10: rejected upload leaves current upload unchanged
                        assert db.get_current_clip(db_path, source="upload") == before

                    elif action == "empty":
                        resp = client.post(
                            "/api/uploads",
                            params={
                                "fileName": "empty.wav",
                                "ownershipConfirmed": "true",
                            },
                            content=b"",
                            headers={"Content-Type": "audio/wav"},
                        )
                        # INV-07: empty body rejected before storage
                        assert resp.status_code == 400
                        assert resp.json()["error"]["code"] == "UPLOAD_FAILED"
                        # INV-10: rejected upload leaves current upload unchanged
                        assert db.get_current_clip(db_path, source="upload") == before

                    elif action == "corrupt":
                        resp = client.post(
                            "/api/uploads",
                            params={
                                "fileName": "corrupt.wav",
                                "ownershipConfirmed": "true",
                            },
                            content=b"NOT_AUDIO_DATA" * 16,
                            headers={"Content-Type": "audio/wav"},
                        )
                        # INV-04: undecodable bytes rejected
                        assert resp.status_code == 422
                        assert resp.json()["error"]["code"] == "INVALID_AUDIO"
                        # INV-10: rejected upload leaves current upload unchanged
                        assert db.get_current_clip(db_path, source="upload") == before

                    elif action == "over_duration":
                        resp = client.post(
                            "/api/uploads",
                            params={
                                "fileName": "long.wav",
                                "ownershipConfirmed": "true",
                            },
                            content=_OVER_WAV_61S,
                            headers={"Content-Type": "audio/wav"},
                        )
                        # INV-05: >60s upload rejected with DURATION_LIMIT
                        assert resp.status_code == 422
                        assert resp.json()["error"]["code"] == "DURATION_LIMIT"
                        # INV-10: rejected upload leaves current upload unchanged
                        assert db.get_current_clip(db_path, source="upload") == before

                    else:
                        resp = client.delete("/api/uploads/current")
                        assert resp.status_code == 204
                        # INV-02: upload slot cleared after delete
                        assert db.get_current_clip(db_path, source="upload") is None

                    # INV-03: upload operations never disturb the recording slot
                    assert db.get_current_clip(db_path, source="recording") == seeded_rec
        finally:
            if prev_db is None:
                os.environ.pop("YAPPIFY_DB_PATH", None)
            else:
                os.environ["YAPPIFY_DB_PATH"] = prev_db
