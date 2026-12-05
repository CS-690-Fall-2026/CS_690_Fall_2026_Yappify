"""API acceptance tests for S-7 (AC-7): audio uploads, validation, and lifecycle."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from .conftest import (
    MAX_CLIP_DURATION_SECONDS,
    MAX_UPLOAD_BYTES,
    AudioFixtures,
    assert_error_response,
    assert_valid_clip_common,
    install_write_failure_triggers,
    remove_write_failure_triggers,
)


def _post_upload(
    client: Any,
    *,
    params: dict[str, Any] | None,
    content: bytes,
    content_type: str | None = None,
) -> Any:
    headers = {"Content-Type": content_type} if content_type is not None else {}
    return client.post("/api/uploads", params=params, content=content, headers=headers)


def test_ac07_valid_upload_saved_and_playable_unpublished(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (S-7 §5, §6, §8 d1/d4/d5/d13/d14, §9; INV-01, INV-04, INV-05, INV-08, INV-09, INV-12, INV-13):
    POST /api/uploads (E3) -> 201 + Location, GET /api/uploads/current (E4) -> 200,
    GET /api/clips/{id}/audio (E8) -> 200 identical bytes with normalized MIME and duration 5.0.
    """
    payload = audio_fixtures.wav_5s
    post_resp = _post_upload(
        client,
        params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
        content=payload,
        content_type="audio/wav",
    )
    assert post_resp.status_code == 201
    assert post_resp.headers.get("location") == "/api/uploads/current"

    clip = post_resp.json()
    assert set(clip.keys()) == {
        "id",
        "ownerId",
        "status",
        "source",
        "mimeType",
        "fileName",
        "durationSeconds",
        "byteSize",
        "audioUrl",
        "createdAt",
    }
    assert_valid_clip_common(
        clip,
        source="upload",
        mime_type="audio/wav",
        byte_size=len(payload),
    )
    assert clip["fileName"] == "tone.wav"
    assert clip["durationSeconds"] == pytest.approx(5.0, abs=1e-6)

    get_resp = client.get("/api/uploads/current")
    assert get_resp.status_code == 200
    assert get_resp.json() == clip

    audio_resp = client.get(clip["audioUrl"])
    assert audio_resp.status_code == 200
    assert audio_resp.headers.get("content-type") == "audio/wav"
    assert audio_resp.headers.get("content-length") == str(len(payload))
    assert audio_resp.headers.get("cache-control") == "no-store"
    assert audio_resp.content == payload


@pytest.mark.parametrize(
    ("fixture_attr", "file_name", "content_type", "expected_mime", "expected_file_name"),
    [
        ("mp3_5s", "song.mp3", "audio/mpeg", "audio/mpeg", "song.mp3"),
        ("mp3_5s", "song.MP3", "audio/mp3", "audio/mpeg", "song.MP3"),
        ("mp3_5s", "song.mp3", "application/octet-stream", "audio/mpeg", "song.mp3"),
        ("mp3_5s", "song.mp3", None, "audio/mpeg", "song.mp3"),
        ("wav_5s", "clip.wav", "audio/wav", "audio/wav", "clip.wav"),
        ("wav_5s", "clip.WAV", "audio/x-wav", "audio/wav", "clip.WAV"),
        ("wav_5s", "clip.wav", "audio/wave", "audio/wav", "clip.wav"),
        ("wav_5s", "clip.wav", "application/octet-stream", "audio/wav", "clip.wav"),
        ("wav_5s", "sub/dir/clip.wav", None, "audio/wav", "clip.wav"),
        ("m4a_5s", "voice.m4a", "audio/mp4", "audio/mp4", "voice.m4a"),
        ("m4a_5s", "voice.M4A", "audio/x-m4a", "audio/mp4", "voice.M4A"),
        ("m4a_5s", "voice.m4a", "audio/m4a", "audio/mp4", "voice.m4a"),
        ("m4a_5s", "voice.m4a", "application/octet-stream", "audio/mp4", "voice.m4a"),
        ("m4a_5s", "voice.m4a", None, "audio/mp4", "voice.m4a"),
    ],
)
def test_ac07_accepts_mp3_wav_m4a_normalized_mime(
    client: Any,
    audio_fixtures: AudioFixtures,
    fixture_attr: str,
    file_name: str,
    content_type: str | None,
    expected_mime: str,
    expected_file_name: str,
) -> None:
    """AC-7 (INV-04, INV-13; S-7 d4, d9; VR-01 step 2; §3, §5 E3): Accepts MP3, WAV,
    and M4A (with permitted MIME variants, octet-stream, or missing MIME) and stores
    normalized mimeType with sanitized fileName.
    """
    payload = getattr(audio_fixtures, fixture_attr)
    resp = _post_upload(
        client,
        params={"fileName": file_name, "ownershipConfirmed": "true"},
        content=payload,
        content_type=content_type,
    )
    assert resp.status_code == 201
    clip = resp.json()
    assert_valid_clip_common(
        clip,
        source="upload",
        mime_type=expected_mime,
        byte_size=len(payload),
    )
    assert clip["fileName"] == expected_file_name


@pytest.mark.parametrize(
    "params",
    [
        {"ownershipConfirmed": "true"},
        {"fileName": "", "ownershipConfirmed": "true"},
        {"fileName": "a" * 256, "ownershipConfirmed": "true"},
        {"fileName": "tone.wav"},
        {"fileName": "tone.wav", "ownershipConfirmed": "maybe"},
    ],
)
def test_ac07_validation_error_422(
    client: Any,
    audio_fixtures: AudioFixtures,
    params: dict[str, Any],
) -> None:
    """AC-7 (VR-01 step 0; §5 E3, §7 UploadQuery): Missing/empty/overlong fileName or
    missing/non-boolean ownershipConfirmed returns 422 VALIDATION_ERROR with details.fields.
    """
    resp = _post_upload(
        client,
        params=params,
        content=audio_fixtures.wav_5s,
        content_type="audio/wav",
    )
    err = assert_error_response(
        resp,
        status_code=422,
        code="VALIDATION_ERROR",
        check_details_exact=False,
    )
    assert isinstance(err["details"], dict)
    assert isinstance(err["details"].get("fields"), list)
    assert len(err["details"]["fields"]) >= 1


def test_ac07_ownership_not_confirmed_422_not_stored(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-12; S-7 d6, d13; VR-01 step 1; §5 E3): ownershipConfirmed=false returns
    422 OWNERSHIP_NOT_CONFIRMED and never stores an upload.
    """
    resp = _post_upload(
        client,
        params={"fileName": "tone.wav", "ownershipConfirmed": "false"},
        content=audio_fixtures.wav_5s,
        content_type="audio/wav",
    )
    assert_error_response(
        resp,
        status_code=422,
        code="OWNERSHIP_NOT_CONFIRMED",
        details=None,
    )
    current = client.get("/api/uploads/current")
    assert_error_response(current, status_code=404, code="CLIP_NOT_FOUND", details=None)


@pytest.mark.parametrize(
    ("fixture_attr", "file_name", "content_type"),
    [
        ("ogg_5s", "clip.ogg", "audio/ogg"),
        ("m4a_5s", "clip.mp4", "audio/mp4"),
        ("wav_5s", "no_extension", "audio/wav"),
        ("wav_5s", "tone.wav", "audio/mpeg"),
        ("mp3_5s", "tone.mp3", "audio/wav"),
        ("m4a_5s", "tone.m4a", "audio/mpeg"),
        ("wav_5s", "tone.wav", "text/plain"),
    ],
)
def test_ac07_unsupported_declared_format_415(
    client: Any,
    audio_fixtures: AudioFixtures,
    fixture_attr: str,
    file_name: str,
    content_type: str,
) -> None:
    """AC-7 (INV-04; S-7 d4, d9; VR-01 step 2; §5 E3): Rejects .ogg, audio-only .mp4,
    missing extension, and conflicting declared Content-Type with 415 UNSUPPORTED_FORMAT.
    """
    resp = _post_upload(
        client,
        params={"fileName": file_name, "ownershipConfirmed": "true"},
        content=getattr(audio_fixtures, fixture_attr),
        content_type=content_type,
    )
    assert_error_response(
        resp,
        status_code=415,
        code="UNSUPPORTED_FORMAT",
        details=None,
    )


def test_ac07_file_too_large_413(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-06; S-7 d11; VR-01 step 3; §5 E3): Payload of 20,971,521 bytes (limit + 1)
    is rejected with 413 FILE_TOO_LARGE and details.limitBytes=20971520.
    """
    oversized = audio_fixtures.wav_exact_20mb + b"\x00"
    assert len(oversized) == MAX_UPLOAD_BYTES + 1
    resp = _post_upload(
        client,
        params={"fileName": "too_big.wav", "ownershipConfirmed": "true"},
        content=oversized,
        content_type="audio/wav",
    )
    assert_error_response(
        resp,
        status_code=413,
        code="FILE_TOO_LARGE",
        details={"limitBytes": MAX_UPLOAD_BYTES},
    )


def test_ac07_exact_size_limit_accepted(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-06; S-7 d11; VR-01 step 3; §5 E3): Exact 20,971,520-byte valid WAV
    within 60 s duration is accepted with 201 and status unpublished.
    """
    payload = audio_fixtures.wav_exact_20mb
    assert len(payload) == MAX_UPLOAD_BYTES
    resp = _post_upload(
        client,
        params={"fileName": "exact_20mb.wav", "ownershipConfirmed": "true"},
        content=payload,
        content_type="audio/wav",
    )
    assert resp.status_code == 201
    clip = resp.json()
    assert_valid_clip_common(
        clip,
        source="upload",
        mime_type="audio/wav",
        byte_size=MAX_UPLOAD_BYTES,
    )
    assert 0 < clip["durationSeconds"] <= MAX_CLIP_DURATION_SECONDS


def test_ac07_empty_body_400(client: Any) -> None:
    """AC-7 (INV-07; VR-01 step 4; §5 E3): Empty request body returns 400 UPLOAD_FAILED."""
    resp = _post_upload(
        client,
        params={"fileName": "empty.wav", "ownershipConfirmed": "true"},
        content=b"",
        content_type="audio/wav",
    )
    assert_error_response(
        resp,
        status_code=400,
        code="UPLOAD_FAILED",
        details=None,
    )


def test_ac07_invalid_audio_422_reasons(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-04, INV-05; AM-03; VR-01 step 5; §5 E3, §6): Rejects content/extension
    mismatch (CONTENT_FORMAT_MISMATCH), undecodable bytes (UNDECODABLE), mid-stream
    corruption in a >60 s file (UNDECODABLE), streams without audio (NO_AUDIO_STREAM),
    and zero-sample WAV (UNDECODABLE/INVALID_DURATION) with 422 INVALID_AUDIO.
    """
    exact_cases = [
        (
            audio_fixtures.wav_5s,
            "spoof.mp3",
            "audio/mpeg",
            "CONTENT_FORMAT_MISMATCH",
        ),
        (
            audio_fixtures.mp3_5s,
            "spoof.wav",
            "audio/wav",
            "CONTENT_FORMAT_MISMATCH",
        ),
        (
            audio_fixtures.corrupt_bytes,
            "corrupt.wav",
            "audio/wav",
            "UNDECODABLE",
        ),
        (
            audio_fixtures.mp3_mid_corrupt_62s,
            "corrupt_end.mp3",
            "audio/mpeg",
            "UNDECODABLE",
        ),
        (
            audio_fixtures.m4a_no_audio_stream,
            "video_only.m4a",
            "audio/mp4",
            "NO_AUDIO_STREAM",
        ),
    ]
    for payload, file_name, content_type, expected_reason in exact_cases:
        resp = _post_upload(
            client,
            params={"fileName": file_name, "ownershipConfirmed": "true"},
            content=payload,
            content_type=content_type,
        )
        assert_error_response(
            resp,
            status_code=422,
            code="INVALID_AUDIO",
            details={"reason": expected_reason},
        )

    zero_resp = _post_upload(
        client,
        params={"fileName": "zero.wav", "ownershipConfirmed": "true"},
        content=audio_fixtures.wav_zero_samples,
        content_type="audio/wav",
    )
    zero_err = assert_error_response(
        zero_resp,
        status_code=422,
        code="INVALID_AUDIO",
        check_details_exact=False,
    )
    assert isinstance(zero_err["details"], dict)
    assert zero_err["details"].get("reason") in {"UNDECODABLE", "INVALID_DURATION"}


def test_ac07_misleading_header_duration_uses_decoded_audio(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-05; AM-04; VR-01 step 6; §6): Container header claiming < 5 s over 61 s
    of actual decoded MP3 samples is rejected with 422 DURATION_LIMIT.
    """
    resp = _post_upload(
        client,
        params={"fileName": "mislead.mp3", "ownershipConfirmed": "true"},
        content=audio_fixtures.mp3_misleading_header_61s,
        content_type="audio/mpeg",
    )
    assert_error_response(
        resp,
        status_code=422,
        code="DURATION_LIMIT",
        details=None,
    )


def test_ac07_duration_limit_422_boundaries(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-05; S-7 d5, d10; AM-04; VR-01 step 6): 60.00 s WAV is accepted (201);
    60.04 s WAV (unrounded) and 61.00 s WAV are rejected with 422 DURATION_LIMIT.
    """
    ok_resp = _post_upload(
        client,
        params={"fileName": "exact_60.wav", "ownershipConfirmed": "true"},
        content=audio_fixtures.wav_60_00s,
        content_type="audio/wav",
    )
    assert ok_resp.status_code == 201
    clip = ok_resp.json()
    assert clip["durationSeconds"] == pytest.approx(60.0, abs=1e-6)
    assert clip["durationSeconds"] <= MAX_CLIP_DURATION_SECONDS

    for file_name, payload in [
        ("over_60_04.wav", audio_fixtures.wav_60_04s),
        ("over_61.wav", audio_fixtures.wav_61s),
    ]:
        err_resp = _post_upload(
            client,
            params={"fileName": file_name, "ownershipConfirmed": "true"},
            content=payload,
            content_type="audio/wav",
        )
        assert_error_response(
            err_resp,
            status_code=422,
            code="DURATION_LIMIT",
            details=None,
        )


def test_ac07_error_precedence(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (VR-01 steps 0-6; AM-05; §4, §6): When multiple checks fail simultaneously,
    the earliest failing step determines the response (0 > 1 > 2 > 3 > 4 > 5 > 6).
    """
    # Step 0 (VALIDATION_ERROR) beats Step 1 (ownership) + Step 2 (format) + Step 4 (empty)
    r0 = _post_upload(
        client,
        params={"fileName": "", "ownershipConfirmed": "false"},
        content=b"",
        content_type="audio/ogg",
    )
    assert_error_response(r0, status_code=422, code="VALIDATION_ERROR", check_details_exact=False)

    # Step 1 (OWNERSHIP_NOT_CONFIRMED) beats Step 2 (format) + Step 3 (size) + Step 4 (empty)
    r1 = _post_upload(
        client,
        params={"fileName": "bad.ogg", "ownershipConfirmed": "false"},
        content=b"",
        content_type="audio/ogg",
    )
    assert_error_response(r1, status_code=422, code="OWNERSHIP_NOT_CONFIRMED", details=None)

    # Step 2 (UNSUPPORTED_FORMAT) beats Step 3 (size) + Step 4 (empty)
    r2 = _post_upload(
        client,
        params={"fileName": "bad.ogg", "ownershipConfirmed": "true"},
        content=b"\x00" * (MAX_UPLOAD_BYTES + 1),
        content_type="audio/ogg",
    )
    assert_error_response(r2, status_code=415, code="UNSUPPORTED_FORMAT", details=None)

    # Step 3 (FILE_TOO_LARGE) beats Step 5 (corrupt content)
    r3 = _post_upload(
        client,
        params={"fileName": "huge_bad.wav", "ownershipConfirmed": "true"},
        content=b"NOT_AUDIO" * ((MAX_UPLOAD_BYTES // 9) + 10),
        content_type="audio/wav",
    )
    assert_error_response(
        r3,
        status_code=413,
        code="FILE_TOO_LARGE",
        details={"limitBytes": MAX_UPLOAD_BYTES},
    )

    # Step 4 (UPLOAD_FAILED) beats Step 5 (decode)
    r4 = _post_upload(
        client,
        params={"fileName": "empty.wav", "ownershipConfirmed": "true"},
        content=b"",
        content_type="audio/wav",
    )
    assert_error_response(r4, status_code=400, code="UPLOAD_FAILED", details=None)

    # Step 5 (INVALID_AUDIO / UNDECODABLE) beats Step 6 (DURATION_LIMIT) on corrupt >60 s MP3
    r5 = _post_upload(
        client,
        params={"fileName": "corrupt_62s.mp3", "ownershipConfirmed": "true"},
        content=audio_fixtures.mp3_mid_corrupt_62s,
        content_type="audio/mpeg",
    )
    assert_error_response(
        r5,
        status_code=422,
        code="INVALID_AUDIO",
        details={"reason": "UNDECODABLE"},
    )


def test_ac07_rejection_preserves_current_upload(
    client: Any,
    db_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-10; S-7 d11, d12, §6; VR-01): Every rejection code (including injected
    decoder unavailability and storage failure) leaves the current upload row, id, and
    audio bytes completely unchanged.
    """
    initial_bytes = audio_fixtures.wav_5s
    init_resp = _post_upload(
        client,
        params={"fileName": "original.wav", "ownershipConfirmed": "true"},
        content=initial_bytes,
        content_type="audio/wav",
    )
    assert init_resp.status_code == 201
    original_clip = init_resp.json()

    def _assert_preserved() -> None:
        cur = client.get("/api/uploads/current")
        assert cur.status_code == 200
        assert cur.json() == original_clip
        aud = client.get(original_clip["audioUrl"])
        assert aud.status_code == 200
        assert aud.content == initial_bytes

    rejection_requests = [
        ({"fileName": "", "ownershipConfirmed": "true"}, audio_fixtures.mp3_5s, "audio/mpeg", 422, "VALIDATION_ERROR"),
        ({"fileName": "next.mp3", "ownershipConfirmed": "false"}, audio_fixtures.mp3_5s, "audio/mpeg", 422, "OWNERSHIP_NOT_CONFIRMED"),
        ({"fileName": "next.ogg", "ownershipConfirmed": "true"}, audio_fixtures.ogg_5s, "audio/ogg", 415, "UNSUPPORTED_FORMAT"),
        ({"fileName": "big.wav", "ownershipConfirmed": "true"}, audio_fixtures.wav_exact_20mb + b"\x00", "audio/wav", 413, "FILE_TOO_LARGE"),
        ({"fileName": "empty.wav", "ownershipConfirmed": "true"}, b"", "audio/wav", 400, "UPLOAD_FAILED"),
        ({"fileName": "bad.wav", "ownershipConfirmed": "true"}, audio_fixtures.corrupt_bytes, "audio/wav", 422, "INVALID_AUDIO"),
        ({"fileName": "long.wav", "ownershipConfirmed": "true"}, audio_fixtures.wav_61s, "audio/wav", 422, "DURATION_LIMIT"),
    ]
    for params, payload, ctype, status, code in rejection_requests:
        resp = _post_upload(client, params=params, content=payload, content_type=ctype)
        assert_error_response(resp, status_code=status, code=code, check_details_exact=False)
        _assert_preserved()

    # 503 DECODER_UNAVAILABLE via PATH shadowing
    empty_bin = tmp_path / "empty_bin"
    empty_bin.mkdir()
    with monkeypatch.context() as mp:
        mp.setenv("PATH", str(empty_bin))
        dec_resp = _post_upload(
            client,
            params={"fileName": "next.mp3", "ownershipConfirmed": "true"},
            content=audio_fixtures.mp3_5s,
            content_type="audio/mpeg",
        )
        assert_error_response(dec_resp, status_code=503, code="DECODER_UNAVAILABLE", details=None)
    _assert_preserved()

    # 500 STORAGE_FAILED via black-box SQLite write-abort trigger (verifies rollback)
    install_write_failure_triggers(db_path)
    try:
        storage_resp = _post_upload(
            client,
            params={"fileName": "next.mp3", "ownershipConfirmed": "true"},
            content=audio_fixtures.mp3_5s,
            content_type="audio/mpeg",
        )
        assert_error_response(storage_resp, status_code=500, code="STORAGE_FAILED", details=None)
    finally:
        remove_write_failure_triggers(db_path)
    _assert_preserved()


def test_ac07_second_upload_replaces_with_new_id(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (INV-11; S-7 d11; §3, §5 E3, E4, E8): A second valid upload atomically replaces
    the previous upload with a strictly greater AUTOINCREMENT id and invalidates the old URL.
    """
    first_resp = _post_upload(
        client,
        params={"fileName": "first.wav", "ownershipConfirmed": "true"},
        content=audio_fixtures.wav_5s,
        content_type="audio/wav",
    )
    assert first_resp.status_code == 201
    first_clip = first_resp.json()
    first_num = assert_valid_clip_common(
        first_clip,
        source="upload",
        mime_type="audio/wav",
        byte_size=len(audio_fixtures.wav_5s),
    )

    second_resp = _post_upload(
        client,
        params={"fileName": "second.mp3", "ownershipConfirmed": "true"},
        content=audio_fixtures.mp3_5s,
        content_type="audio/mpeg",
    )
    assert second_resp.status_code == 201
    second_clip = second_resp.json()
    second_num = assert_valid_clip_common(
        second_clip,
        source="upload",
        mime_type="audio/mpeg",
        byte_size=len(audio_fixtures.mp3_5s),
    )
    assert second_num > first_num

    current_resp = client.get("/api/uploads/current")
    assert current_resp.status_code == 200
    assert current_resp.json() == second_clip

    old_audio = client.get(first_clip["audioUrl"])
    assert_error_response(old_audio, status_code=404, code="CLIP_NOT_FOUND", details=None)

    new_audio = client.get(second_clip["audioUrl"])
    assert new_audio.status_code == 200
    assert new_audio.content == audio_fixtures.mp3_5s


def test_ac07_get_current_upload_404_when_none(client: Any) -> None:
    """AC-7 (§5 E4): GET /api/uploads/current returns 404 CLIP_NOT_FOUND when empty."""
    resp = client.get("/api/uploads/current")
    assert_error_response(resp, status_code=404, code="CLIP_NOT_FOUND", details=None)


def test_ac07_delete_current_upload_idempotent_204(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-7 (§5 E5, E4, E8): DELETE /api/uploads/current returns 204 with an empty body
    both when empty and when a current upload exists, clearing E4 and E8.
    """
    del_empty = client.delete("/api/uploads/current")
    assert del_empty.status_code == 204
    assert del_empty.content == b""

    up_resp = _post_upload(
        client,
        params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
        content=audio_fixtures.wav_5s,
        content_type="audio/wav",
    )
    assert up_resp.status_code == 201
    clip = up_resp.json()

    del_existing = client.delete("/api/uploads/current")
    assert del_existing.status_code == 204
    assert del_existing.content == b""

    assert_error_response(client.get("/api/uploads/current"), status_code=404, code="CLIP_NOT_FOUND", details=None)
    assert_error_response(client.get(clip["audioUrl"]), status_code=404, code="CLIP_NOT_FOUND", details=None)

    del_again = client.delete("/api/uploads/current")
    assert del_again.status_code == 204
    assert del_again.content == b""
