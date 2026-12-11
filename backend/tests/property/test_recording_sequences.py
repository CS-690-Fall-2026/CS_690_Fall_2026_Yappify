"""Property-based tests for recording & coexistence request sequences (INV-03, INV-08, INV-09, INV-13, INV-14, INV-18)."""

from __future__ import annotations

import io
import math
import struct
import subprocess
import sys
import tempfile
import wave
from contextlib import closing
from pathlib import Path
from typing import Any, Literal

from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import db  # noqa: E402
from app.config import Settings  # noqa: E402
from app.config import MOCK_USER_ID
from app.main import create_app  # noqa: E402

_ALLOWED_RECORDING_MIMES = frozenset(
    {"audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg"}
)


def _make_wav(*, duration_seconds: float = 0.25, sample_rate: int = 8_000) -> bytes:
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


def _transcode_audio(wav_bytes: bytes, ffmpeg_args: list[str], out_name: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        src = tmp_dir / "in.wav"
        dst = tmp_dir / out_name
        src.write_bytes(wav_bytes)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(src), *ffmpeg_args, str(dst)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return dst.read_bytes()


_WAV_BYTES = _make_wav(duration_seconds=0.25)
_WEBM_BYTES = _transcode_audio(
    _WAV_BYTES, ["-c:a", "libopus", "-b:a", "24k", "-f", "webm"], "rec.webm"
)
_FLAC_BYTES = _transcode_audio(
    _WAV_BYTES, ["-c:a", "flac", "-f", "flac"], "rec.flac"
)

ActionKind = Literal[
    "rec_valid_webm",
    "rec_valid_wav",
    "rec_valid_wav_octet",
    "rec_non_audio_415",
    "rec_empty_400",
    "rec_corrupt_422",
    "rec_unsupported_container_422",
    "rec_mime_mismatch_422",
    "upload_valid_wav",
    "upload_delete",
]

_ALL_ACTIONS: list[ActionKind] = [
    "rec_valid_webm",
    "rec_valid_wav",
    "rec_valid_wav_octet",
    "rec_non_audio_415",
    "rec_empty_400",
    "rec_corrupt_422",
    "rec_unsupported_container_422",
    "rec_mime_mismatch_422",
    "upload_valid_wav",
    "upload_delete",
]


@settings(max_examples=15, deadline=None)
@given(actions=st.lists(st.sampled_from(_ALL_ACTIONS), min_size=1, max_size=10))
def test_recording_sequence_invariants(actions: list[ActionKind]) -> None:
    """Random valid/invalid recording and upload sequences preserve INV-03 and recording invariants."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "prop_recordings.db"
        app = create_app(
            Settings(
                db_path=db_path,
                test_mode=False,
                probe_timeout_seconds=10.0,
                upload_decode_timeout_seconds=30.0,
                recording_decode_timeout_seconds=120.0,
            )
        )

        expected_rec: dict[str, Any] | None = None
        expected_rec_bytes: bytes | None = None
        expected_upload: dict[str, Any] | None = None
        expected_upload_bytes: bytes | None = None
        last_rec_id = 0

        with TestClient(app) as client:
            for idx, action in enumerate(actions):
                rec_before = db.get_current_clip(db_path, source="recording")
                upload_before = db.get_current_clip(db_path, source="upload")

                if action == "rec_valid_webm":
                    resp = client.post(
                        "/api/recordings",
                        content=_WEBM_BYTES,
                        headers={"Content-Type": "audio/webm"},
                    )
                    assert resp.status_code == 201
                    body = resp.json()
                    numeric_id = int(body["id"].split("-", 1)[1])
                    assert numeric_id > last_rec_id
                    last_rec_id = numeric_id
                    # INV-18: MIME is derived from actual content (audio/webm)
                    assert body["mimeType"] == "audio/webm"
                    assert body["mimeType"] in _ALLOWED_RECORDING_MIMES
                    # INV-09: every clip is unpublished
                    assert body["status"] == "unpublished"
                    # INV-13: recordings have no original_filename
                    assert "fileName" not in body
                    # INV-14: duration is finite and >= 0
                    assert math.isfinite(body["durationSeconds"])
                    assert body["durationSeconds"] >= 0
                    expected_rec = body
                    expected_rec_bytes = _WEBM_BYTES

                elif action in ("rec_valid_wav", "rec_valid_wav_octet"):
                    header_mime = (
                        "audio/wav"
                        if action == "rec_valid_wav"
                        else "application/octet-stream"
                    )
                    resp = client.post(
                        "/api/recordings",
                        content=_WAV_BYTES,
                        headers={"Content-Type": header_mime},
                    )
                    assert resp.status_code == 201
                    body = resp.json()
                    numeric_id = int(body["id"].split("-", 1)[1])
                    assert numeric_id > last_rec_id
                    last_rec_id = numeric_id
                    # INV-18: derived MIME is audio/wav regardless of octet-stream header
                    assert body["mimeType"] == "audio/wav"
                    assert body["mimeType"] in _ALLOWED_RECORDING_MIMES
                    # INV-09: every clip is unpublished
                    assert body["status"] == "unpublished"
                    # INV-13: recordings have no original_filename
                    assert "fileName" not in body
                    # INV-14: duration is finite and >= 0
                    assert math.isfinite(body["durationSeconds"])
                    assert body["durationSeconds"] >= 0
                    expected_rec = body
                    expected_rec_bytes = _WAV_BYTES

                elif action == "rec_non_audio_415":
                    resp = client.post(
                        "/api/recordings",
                        content=_WAV_BYTES,
                        headers={"Content-Type": "text/plain"},
                    )
                    assert resp.status_code == 415
                    assert resp.json()["error"]["code"] == "UNSUPPORTED_FORMAT"
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                elif action == "rec_empty_400":
                    resp = client.post(
                        "/api/recordings",
                        content=b"",
                        headers={"Content-Type": "audio/webm"},
                    )
                    assert resp.status_code == 400
                    assert resp.json()["error"]["code"] == "UPLOAD_FAILED"
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                elif action == "rec_corrupt_422":
                    resp = client.post(
                        "/api/recordings",
                        content=b"CORRUPT_RECORDING_" * 16,
                        headers={"Content-Type": "audio/webm"},
                    )
                    assert resp.status_code == 422
                    assert resp.json()["error"]["code"] == "INVALID_AUDIO"
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                elif action == "rec_unsupported_container_422":
                    resp = client.post(
                        "/api/recordings",
                        content=_FLAC_BYTES,
                        headers={"Content-Type": "audio/flac"},
                    )
                    assert resp.status_code == 422
                    assert resp.json()["error"]["code"] == "INVALID_AUDIO"
                    assert resp.json()["error"]["details"] == {
                        "reason": "UNSUPPORTED_CONTAINER"
                    }
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                elif action == "rec_mime_mismatch_422":
                    resp = client.post(
                        "/api/recordings",
                        content=_WEBM_BYTES,
                        headers={"Content-Type": "audio/ogg"},
                    )
                    assert resp.status_code == 422
                    assert resp.json()["error"]["code"] == "INVALID_AUDIO"
                    assert resp.json()["error"]["details"] == {
                        "reason": "CONTENT_FORMAT_MISMATCH"
                    }
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                elif action == "upload_valid_wav":
                    resp = client.post(
                        "/api/uploads",
                        params={
                            "fileName": f"up_{idx}.wav",
                            "ownershipConfirmed": "true",
                        },
                        content=_WAV_BYTES,
                        headers={"Content-Type": "audio/wav"},
                    )
                    assert resp.status_code == 201
                    expected_upload = resp.json()
                    expected_upload_bytes = _WAV_BYTES
                    # INV-03: upload operations never disturb the recording slot
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                else:  # upload_delete
                    resp = client.delete("/api/uploads/current")
                    assert resp.status_code == 204
                    expected_upload = None
                    expected_upload_bytes = None
                    # INV-03: deleting the upload never disturbs the recording slot
                    assert db.get_current_clip(db_path, source="recording") == rec_before

                # INV-03: recording requests never disturb the upload slot
                if action not in ("upload_valid_wav", "upload_delete"):
                    assert db.get_current_clip(db_path, source="upload") == upload_before

                # INV-03: at most one current recording and one current upload row exist in SQLite
                with closing(db.connect(db_path)) as conn:
                    rec_count = conn.execute(
                        "SELECT COUNT(*) FROM clips WHERE owner_id = ? AND source = 'recording'",
                        (MOCK_USER_ID,),
                    ).fetchone()[0]
                    up_count = conn.execute(
                        "SELECT COUNT(*) FROM clips WHERE owner_id = ? AND source = 'upload'",
                        (MOCK_USER_ID,),
                    ).fetchone()[0]
                assert rec_count == (0 if expected_rec is None else 1)
                assert up_count == (0 if expected_upload is None else 1)

                # INV-03 & INV-08: API GET endpoints reflect exact current slots and unmodified bytes
                r_rec = client.get("/api/recordings/current")
                if expected_rec is None:
                    assert r_rec.status_code == 404
                    assert r_rec.json()["error"]["code"] == "CLIP_NOT_FOUND"
                else:
                    assert r_rec.status_code == 200
                    assert r_rec.json() == expected_rec
                    # INV-13: DB original_filename remains NULL for recordings
                    rec_row = db.get_current_clip(db_path, source="recording")
                    assert rec_row is not None and rec_row.original_filename is None
                    # INV-08: served recording bytes are identical to received bytes
                    r_rec_audio = client.get(expected_rec["audioUrl"])
                    assert r_rec_audio.status_code == 200
                    assert r_rec_audio.content == expected_rec_bytes

                r_up = client.get("/api/uploads/current")
                if expected_upload is None:
                    assert r_up.status_code == 404
                    assert r_up.json()["error"]["code"] == "CLIP_NOT_FOUND"
                else:
                    assert r_up.status_code == 200
                    assert r_up.json() == expected_upload
                    # INV-08: served upload bytes are identical to received bytes
                    r_up_audio = client.get(expected_upload["audioUrl"])
                    assert r_up_audio.status_code == 200
                    assert r_up_audio.content == expected_upload_bytes
