"""API acceptance test for AC-1 & AC-7 upload and recording slot coexistence."""

from __future__ import annotations

from typing import Any

from .conftest import (
    AudioFixtures,
    assert_error_response,
    assert_valid_clip_common,
)


def test_ac01_ac07_recording_and_upload_coexist(
    client: Any,
    audio_fixtures: AudioFixtures,
) -> None:
    """AC-1 & AC-7 (INV-02, INV-03; OQ-5; §3, §5 E3-E8): One current upload and one
    current recording coexist independently for the user, both remain `unpublished`,
    and deleting the upload does not disturb the current recording.
    """
    up_resp = client.post(
        "/api/uploads",
        params={"fileName": "tone.wav", "ownershipConfirmed": "true"},
        content=audio_fixtures.wav_5s,
        headers={"Content-Type": "audio/wav"},
    )
    assert up_resp.status_code == 201
    upload_clip = up_resp.json()
    assert_valid_clip_common(
        upload_clip,
        source="upload",
        mime_type="audio/wav",
        byte_size=len(audio_fixtures.wav_5s),
    )

    rec_resp = client.post(
        "/api/recordings",
        content=audio_fixtures.webm_5s,
        headers={"Content-Type": "audio/webm;codecs=opus"},
    )
    assert rec_resp.status_code == 201
    recording_clip = rec_resp.json()
    assert_valid_clip_common(
        recording_clip,
        source="recording",
        mime_type="audio/webm",
        byte_size=len(audio_fixtures.webm_5s),
    )

    assert upload_clip["id"] != recording_clip["id"]

    assert client.get("/api/uploads/current").json() == upload_clip
    assert client.get("/api/recordings/current").json() == recording_clip

    up_audio = client.get(upload_clip["audioUrl"])
    assert up_audio.status_code == 200
    assert up_audio.content == audio_fixtures.wav_5s

    rec_audio = client.get(recording_clip["audioUrl"])
    assert rec_audio.status_code == 200
    assert rec_audio.content == audio_fixtures.webm_5s

    del_resp = client.delete("/api/uploads/current")
    assert del_resp.status_code == 204
    assert del_resp.content == b""

    assert_error_response(
        client.get("/api/uploads/current"),
        status_code=404,
        code="CLIP_NOT_FOUND",
        details=None,
    )
    assert client.get("/api/recordings/current").status_code == 200
    assert client.get("/api/recordings/current").json() == recording_clip
    still_rec_audio = client.get(recording_clip["audioUrl"])
    assert still_rec_audio.status_code == 200
    assert still_rec_audio.content == audio_fixtures.webm_5s
