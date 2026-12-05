"""API acceptance tests for S-1 (AC-1): recording submission, retrieval, and validation."""

from __future__ import annotations

from typing import Any

import pytest

from .conftest import (
    MAX_RECORDING_BYTES,
    AudioFixtures,
    assert_error_response,
    assert_valid_clip_common,
)


def test_ac01_completed_recording_saved_and_playable(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 (S-1 §5, §8, §9; INV-01, INV-07, INV-08, INV-09, INV-13, INV-18; VR-02):
    POST /api/recordings (E6) -> 201 + Location, GET /api/recordings/current (E7) -> 200,
    GET /api/clips/{id}/audio (E8) -> 200 identical bytes and playable MIME.
    """
    payload = audio_fixtures.webm_5s
    post_resp = client.post(
        "/api/recordings",
        content=payload,
        headers={"Content-Type": "audio/webm;codecs=opus"},
    )
    assert post_resp.status_code == 201
    assert post_resp.headers.get("location") == "/api/recordings/current"

    clip = post_resp.json()
    assert set(clip.keys()) == {
        "id",
        "ownerId",
        "status",
        "source",
        "mimeType",
        "durationSeconds",
        "byteSize",
        "audioUrl",
        "createdAt",
    }
    assert_valid_clip_common(
        clip,
        source="recording",
        mime_type="audio/webm",
        byte_size=len(payload),
    )
    assert clip["durationSeconds"] == pytest.approx(5.0, abs=0.1)

    get_resp = client.get("/api/recordings/current")
    assert get_resp.status_code == 200
    assert get_resp.json() == clip

    audio_resp = client.get(clip["audioUrl"])
    assert audio_resp.status_code == 200
    assert audio_resp.headers.get("content-type") == "audio/webm"
    assert audio_resp.headers.get("content-length") == str(len(payload))
    assert audio_resp.headers.get("cache-control") == "no-store"
    assert audio_resp.content == payload


@pytest.mark.parametrize(
    "content_type",
    [
        "text/plain",
        "application/json",
        "video/webm",
        "image/png",
        "not-a-valid-mime",
    ],
)
def test_ac01_declared_type_not_audio_415(
    client: Any,
    audio_fixtures: AudioFixtures,
    content_type: str,
) -> None:
    """AC-1 (VR-02 step 1; §5 E6): Non-audio Content-Type other than
    application/octet-stream is rejected with 415 UNSUPPORTED_FORMAT (DECLARED_TYPE_NOT_AUDIO).
    """
    resp = client.post(
        "/api/recordings",
        content=audio_fixtures.webm_5s,
        headers={"Content-Type": content_type},
    )
    assert_error_response(
        resp,
        status_code=415,
        code="UNSUPPORTED_FORMAT",
        details={"reason": "DECLARED_TYPE_NOT_AUDIO"},
    )


def test_ac01_recording_too_large_413(client: Any) -> None:
    """AC-1 (INV-06; VR-02 step 2; OQ-7; §5 E6): Recording payload exceeding
    52,428,800 bytes is rejected with 413 FILE_TOO_LARGE and limitBytes=52428800.
    """
    oversized = b"\x00" * (MAX_RECORDING_BYTES + 1)
    resp = client.post(
        "/api/recordings",
        content=oversized,
        headers={"Content-Type": "audio/webm"},
    )
    assert_error_response(
        resp,
        status_code=413,
        code="FILE_TOO_LARGE",
        details={"limitBytes": MAX_RECORDING_BYTES},
    )


@pytest.mark.parametrize(
    "headers",
    [
        {"Content-Type": "audio/webm"},
        {},
    ],
)
def test_ac01_empty_recording_400(client: Any, headers: dict[str, str]) -> None:
    """AC-1 (INV-07; VR-02 step 3; §5 E6): Empty recording body yields 400 UPLOAD_FAILED."""
    resp = client.post("/api/recordings", content=b"", headers=headers)
    assert_error_response(
        resp,
        status_code=400,
        code="UPLOAD_FAILED",
        details=None,
    )


def test_ac01_invalid_recording_422_reasons(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 (INV-14; AM-10, AM-11; VR-02 step 4; §5 E6, §6): Rejects undecodable bytes
    (UNDECODABLE), unsupported containers (UNSUPPORTED_CONTAINER), streams without audio
    (NO_AUDIO_STREAM), and zero-sample audio (UNDECODABLE) with 422 INVALID_AUDIO.
    """
    cases = [
        (
            audio_fixtures.corrupt_bytes,
            "audio/webm",
            "UNDECODABLE",
        ),
        (
            audio_fixtures.flac_5s,
            "audio/flac",
            "UNSUPPORTED_CONTAINER",
        ),
        (
            audio_fixtures.m4a_no_audio_stream,
            "application/octet-stream",
            "NO_AUDIO_STREAM",
        ),
        (
            audio_fixtures.wav_zero_samples,
            "audio/wav",
            "UNDECODABLE",
        ),
    ]
    for payload, content_type, expected_reason in cases:
        resp = client.post(
            "/api/recordings",
            content=payload,
            headers={"Content-Type": content_type},
        )
        assert_error_response(
            resp,
            status_code=422,
            code="INVALID_AUDIO",
            details={"reason": expected_reason},
        )


def test_ac01_accepts_webm_and_longer_than_60s(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 (OQ-1, OQ-6, AM-09, AM-10; VR-02; §5 E6): S-7 format restrictions and 60 s
    cap do not apply to recordings; 65 s WebM/Opus is accepted with 201 and status unpublished.
    """
    payload = audio_fixtures.webm_65s
    resp = client.post(
        "/api/recordings",
        content=payload,
        headers={"Content-Type": "audio/webm;codecs=opus"},
    )
    assert resp.status_code == 201
    clip = resp.json()
    assert_valid_clip_common(
        clip,
        source="recording",
        mime_type="audio/webm",
        byte_size=len(payload),
    )
    assert clip["durationSeconds"] > 60.0
    assert clip["durationSeconds"] == pytest.approx(65.0, abs=0.2)


@pytest.mark.parametrize(
    ("fixture_attr", "declared_content_type", "expected_mime"),
    [
        ("ogg_5s", "application/octet-stream", "audio/ogg"),
        ("wav_5s", None, "audio/wav"),
        ("mp3_5s", "audio/mp3", "audio/mpeg"),
        ("m4a_5s", "audio/x-m4a", "audio/mp4"),
        ("webm_5s", "audio/webm;codecs=opus", "audio/webm"),
    ],
)
def test_ac01_mime_derived_from_content_not_header(
    client: Any,
    audio_fixtures: AudioFixtures,
    fixture_attr: str,
    declared_content_type: str | None,
    expected_mime: str,
) -> None:
    """AC-1 (INV-18; AM-10; VR-02 steps 4, 5, 7; §5 E6, E8): Stored mimeType is always
    derived from decoded container content rather than the raw request Content-Type header.
    """
    payload = getattr(audio_fixtures, fixture_attr)
    headers = {"Content-Type": declared_content_type} if declared_content_type else {}
    resp = client.post("/api/recordings", content=payload, headers=headers)
    assert resp.status_code == 201
    clip = resp.json()
    assert_valid_clip_common(
        clip,
        source="recording",
        mime_type=expected_mime,
        byte_size=len(payload),
    )

    audio_resp = client.get(clip["audioUrl"])
    assert audio_resp.status_code == 200
    assert audio_resp.headers.get("content-type") == expected_mime


def test_ac01_declared_mime_mismatch_rejected(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 (INV-18; VR-02 step 5; §5 E6): When declared audio/* essence contradicts the
    actual container, returns 422 INVALID_AUDIO with reason CONTENT_FORMAT_MISMATCH.
    """
    mismatch_cases = [
        (audio_fixtures.wav_5s, "audio/webm"),
        (audio_fixtures.webm_5s, "audio/ogg"),
        (audio_fixtures.mp3_5s, "audio/wav"),
    ]
    for payload, declared in mismatch_cases:
        resp = client.post(
            "/api/recordings",
            content=payload,
            headers={"Content-Type": declared},
        )
        assert_error_response(
            resp,
            status_code=422,
            code="INVALID_AUDIO",
            details={"reason": "CONTENT_FORMAT_MISMATCH"},
        )


def test_ac01_new_recording_replaces_previous(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 (INV-03, OQ-5; §3, §5 E6, E7, E8): Submitting a new recording replaces the
    previous recording slot with a strictly greater id and invalidates the old clip URL.
    """
    first_resp = client.post(
        "/api/recordings",
        content=audio_fixtures.webm_5s,
        headers={"Content-Type": "audio/webm"},
    )
    assert first_resp.status_code == 201
    first_clip = first_resp.json()
    first_num = assert_valid_clip_common(
        first_clip,
        source="recording",
        mime_type="audio/webm",
        byte_size=len(audio_fixtures.webm_5s),
    )

    second_resp = client.post(
        "/api/recordings",
        content=audio_fixtures.ogg_5s,
        headers={"Content-Type": "audio/ogg"},
    )
    assert second_resp.status_code == 201
    second_clip = second_resp.json()
    second_num = assert_valid_clip_common(
        second_clip,
        source="recording",
        mime_type="audio/ogg",
        byte_size=len(audio_fixtures.ogg_5s),
    )
    assert second_num > first_num

    current_resp = client.get("/api/recordings/current")
    assert current_resp.status_code == 200
    assert current_resp.json() == second_clip

    old_audio = client.get(first_clip["audioUrl"])
    assert_error_response(
        old_audio,
        status_code=404,
        code="CLIP_NOT_FOUND",
        details=None,
    )

    new_audio = client.get(second_clip["audioUrl"])
    assert new_audio.status_code == 200
    assert new_audio.content == audio_fixtures.ogg_5s


def test_ac01_get_current_recording_404_when_none(client: Any) -> None:
    """AC-1 (§5 E7): GET /api/recordings/current returns 404 CLIP_NOT_FOUND when empty."""
    resp = client.get("/api/recordings/current")
    assert_error_response(
        resp,
        status_code=404,
        code="CLIP_NOT_FOUND",
        details=None,
    )
