"""API acceptance tests for AC-1 & AC-7 shared audio delivery endpoint (E8)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import pytest

from .conftest import (
    AudioFixtures,
    assert_error_response,
    corrupt_clip_sha256_in_db,
)


def test_ac01_ac07_audio_bytes_roundtrip_identical(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (INV-08; AM-07; OQ-10; §5 E3, E6, E8): Stored and served bytes via
    GET /api/clips/{clipId}/audio are byte-identical to original WAV, MP3, M4A uploads
    and WebM/Ogg recordings, with exact Content-Type, Content-Length, Cache-Control: no-store,
    a full 200 response when no Range header is sent, and a 206 slice for a single
    satisfiable Range header (amended 2026-12-11; see docs/backend-design.md §11).
    """
    upload_cases = [
        ("tone.wav", "audio/wav", audio_fixtures.wav_5s, "audio/wav"),
        ("tone.mp3", "audio/mpeg", audio_fixtures.mp3_5s, "audio/mpeg"),
        ("tone.m4a", "audio/mp4", audio_fixtures.m4a_5s, "audio/mp4"),
    ]
    for file_name, req_ctype, payload, expected_mime in upload_cases:
        post_resp = client.post(
            "/api/uploads",
            params={"fileName": file_name, "ownershipConfirmed": "true"},
            content=payload,
            headers={"Content-Type": req_ctype},
        )
        assert post_resp.status_code == 201
        clip = post_resp.json()

        audio_resp = client.get(clip["audioUrl"])
        assert audio_resp.status_code == 200
        assert audio_resp.headers.get("content-type") == expected_mime
        assert audio_resp.headers.get("content-length") == str(len(payload))
        assert audio_resp.headers.get("cache-control") == "no-store"
        assert audio_resp.content == payload
        assert hashlib.sha256(audio_resp.content).hexdigest() == hashlib.sha256(payload).hexdigest()

    recording_cases = [
        ("audio/webm;codecs=opus", audio_fixtures.webm_5s, "audio/webm"),
        ("audio/ogg", audio_fixtures.ogg_5s, "audio/ogg"),
    ]
    for req_ctype, payload, expected_mime in recording_cases:
        post_resp = client.post(
            "/api/recordings",
            content=payload,
            headers={"Content-Type": req_ctype},
        )
        assert post_resp.status_code == 201
        clip = post_resp.json()

        audio_resp = client.get(clip["audioUrl"])
        assert audio_resp.status_code == 200
        assert audio_resp.headers.get("content-type") == expected_mime
        assert audio_resp.headers.get("content-length") == str(len(payload))
        assert audio_resp.headers.get("cache-control") == "no-store"
        assert audio_resp.content == payload

        # Amended 2026-12-11 (docs/backend-design.md §11 "Byte-range audio delivery"):
        # OQ-10 deferred Range so the browser had to download a whole clip to learn its
        # duration. A single satisfiable Range now returns exactly those bytes with 206.
        range_resp = client.get(clip["audioUrl"], headers={"Range": "bytes=0-15"})
        assert range_resp.status_code == 206
        assert range_resp.content == payload[:16]
        assert range_resp.headers.get("content-range") == f"bytes 0-15/{len(payload)}"
        assert range_resp.headers.get("accept-ranges") == "bytes"


@pytest.mark.parametrize(
    "raw_clip_id",
    [
        "abc",
        "clip-0",
        "clip-01",
        "123",
        "clip--1",
        "clip-99999999999999999999",
        "clip-999999",
    ],
)
def test_ac01_ac07_malformed_or_unknown_clip_id_404_never_422(
    client: Any,
    raw_clip_id: str,
) -> None:
    """AC-1 & AC-7 (§5 E8 clipId consistency): Malformed, zero/leading-zero, overflow,
    and unknown clipIds all return 404 CLIP_NOT_FOUND and never 422.
    """
    resp = client.get(f"/api/clips/{raw_clip_id}/audio")
    assert_error_response(
        resp,
        status_code=404,
        code="CLIP_NOT_FOUND",
        details=None,
    )


def test_ac01_ac07_stored_hash_mismatch_returns_500(
    client: Any,
    db_path: Path,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (INV-08; §5 E8, §8): When stored sha256 in SQLite disagrees with the
    stored audio BLOB on read, GET /api/clips/{clipId}/audio returns 500 STORAGE_FAILED.
    """
    post_resp = client.post(
        "/api/uploads",
        params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
        content=audio_fixtures.wav_5s,
        headers={"Content-Type": "audio/wav"},
    )
    assert post_resp.status_code == 201
    clip = post_resp.json()

    corrupt_clip_sha256_in_db(db_path, clip["id"])

    audio_resp = client.get(clip["audioUrl"])
    assert_error_response(
        audio_resp,
        status_code=500,
        code="STORAGE_FAILED",
        details=None,
    )
