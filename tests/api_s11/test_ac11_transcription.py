"""S-11 API acceptance tests (AC-11.1, 11.2, 11.6–11.11, 11.13), docs/design/S-11.md §9.2."""

from __future__ import annotations

import sqlite3
import time
from typing import Any

from .conftest import (
    FAKE_ENV,
    MOCK_USER_ID,
    assert_error,
    assert_transcription_shape,
    get_transcription,
    numeric,
    publish,
    record,
    script,
    transcription_rows,
    upload,
    wait_for,
)


def test_ac11_recording_upload_and_published_clip_are_transcribed(make_client, speech_wav):
    client = make_client(FAKE_ENV)
    rec = record(client, speech_wav)
    up = upload(client, speech_wav)
    pub = publish(client, speech_wav)

    # Save responses are unchanged by S-11: no transcription field is added.
    assert "transcription" not in rec and "transcription" not in up
    assert pub["transcript"] == "Creator typed this."  # creator transcript preserved, separate

    for clip in (rec, up, pub):
        body = wait_for(client, clip["id"], {"completed"})
        assert_transcription_shape(body, clip["id"])
        assert body["noSpeech"] is False
        assert body["text"].strip()
        assert body["attempts"] == 1

    # The automatic transcription never overwrites the creator-entered transcript.
    assert client.get(f"/api/clips/{pub['id']}").json()["transcript"] == "Creator typed this."


def test_ac11_save_and_playback_do_not_wait_for_transcription(make_client, speech_wav):
    client = make_client(FAKE_ENV)
    script(client, {"delaySeconds": 3})
    started = time.monotonic()
    clip = upload(client, speech_wav)
    assert time.monotonic() - started < 2.5, "upload waited for transcription"

    pending = get_transcription(client, clip["id"]).json()
    assert pending["status"] in {"pending", "processing"}
    audio = client.get(clip["audioUrl"])
    assert audio.status_code == 200
    assert audio.content == speech_wav

    assert wait_for(client, clip["id"])["status"] == "completed"


def test_ac11_retry_failed_owner_only_and_conflict_when_not_failed(make_client, speech_wav):
    client = make_client(FAKE_ENV)
    other = client.post("/api/users", json={"username": "s11_other"})
    assert other.status_code == 201, other.text
    other_id = other.json()["id"]

    script(client, {"failWith": "INFERENCE_FAILED"})
    clip = publish(client, speech_wav)
    failed = wait_for(client, clip["id"])
    assert failed["status"] == "failed"
    assert failed["error"]["code"] == "INFERENCE_FAILED"
    assert_transcription_shape(failed, clip["id"])

    clip_path = f"/api/clips/{clip['id']}/transcription"
    assert_error(client.post(clip_path), 401, "UNAUTHORIZED")
    assert_error(client.post(clip_path, headers={"X-User-Id": str(other_id)}), 403, "FORBIDDEN")
    assert_error(client.post("/api/clips/clip-999999/transcription", headers={"X-User-Id": MOCK_USER_ID}),
                 404, "CLIP_NOT_FOUND")

    retried = client.post(clip_path, headers={"X-User-Id": MOCK_USER_ID})
    assert retried.status_code == 202, retried.text
    assert retried.json()["status"] == "pending"
    done = wait_for(client, clip["id"])
    assert done["status"] == "completed"

    conflict = client.post(clip_path, headers={"X-User-Id": MOCK_USER_ID})
    assert_error(conflict, 409, "TRANSCRIPTION_NOT_RETRYABLE")


def test_ac11_silent_audio_completes_with_no_speech(make_client, silent_wav):
    client = make_client(FAKE_ENV)
    clip = upload(client, silent_wav, name="silence.wav")
    body = wait_for(client, clip["id"])
    assert body["status"] == "completed"
    assert body["noSpeech"] is True
    assert body["text"] == ""
    assert body["language"] is None and body["languageProbability"] is None
    assert body["error"] is None


def test_ac11_language_detected_and_stored(make_client, speech_wav):
    client = make_client(FAKE_ENV)
    script(client, {"text": "Bonjour tout le monde.", "language": "fr", "languageProbability": 0.97})
    clip = upload(client, speech_wav)
    body = wait_for(client, clip["id"])
    assert body["status"] == "completed"
    assert body["text"] == "Bonjour tout le monde."
    assert body["language"] == "fr"
    assert abs(body["languageProbability"] - 0.97) < 1e-9


def test_ac11_replacement_and_deletion_remove_transcription(make_client, db_path, speech_wav, other_wav):
    client = make_client(FAKE_ENV)
    first = upload(client, speech_wav)
    wait_for(client, first["id"])
    second = upload(client, other_wav, name="other.wav")
    assert numeric(second["id"]) > numeric(first["id"])
    assert_error(get_transcription(client, first["id"]), 404, "CLIP_NOT_FOUND")
    wait_for(client, second["id"])

    pub = publish(client, speech_wav)
    wait_for(client, pub["id"])
    assert client.delete(f"/api/clips/{pub['id']}", headers={"X-User-Id": MOCK_USER_ID}).status_code == 204
    assert client.delete("/api/uploads/current").status_code == 204

    remaining = {row[0] for row in transcription_rows(db_path)}
    assert numeric(first["id"]) not in remaining
    assert numeric(second["id"]) not in remaining
    assert numeric(pub["id"]) not in remaining


def test_ac11_late_result_for_replaced_clip_is_discarded(make_client, db_path, speech_wav, other_wav):
    client = make_client(FAKE_ENV)
    script(client, {"text": "OLD CLIP TEXT", "delaySeconds": 1.5})
    first = upload(client, speech_wav)
    wait_for(client, first["id"], {"processing"})
    second = upload(client, other_wav, name="other.wav")  # replaces the slot mid-transcription

    body = wait_for(client, second["id"])
    assert body["status"] == "completed"
    assert body["text"] != "OLD CLIP TEXT"
    time.sleep(2.0)  # let the old job finish and attempt its (fenced) write
    assert_error(get_transcription(client, first["id"]), 404, "CLIP_NOT_FOUND")
    assert [row[0] for row in transcription_rows(db_path)] == [numeric(second["id"])]
    assert wait_for(client, second["id"])["text"] != "OLD CLIP TEXT"


def test_ac11_failures_leave_clip_and_audio_intact(make_client, speech_wav):
    client = make_client(FAKE_ENV)
    for code in ("ENGINE_UNAVAILABLE", "AUDIO_DECODE_FAILED", "TIMEOUT", "INFERENCE_FAILED"):
        script(client, {"failWith": code})
        clip = upload(client, speech_wav)
        body = wait_for(client, clip["id"])
        assert body["status"] == "failed" and body["error"]["code"] == code
        current = client.get("/api/uploads/current")
        assert current.status_code == 200 and current.json() == clip
        audio = client.get(clip["audioUrl"])
        assert audio.status_code == 200 and audio.content == speech_wav


def test_ac11_worker_never_writes_clips_table(make_client, db_path, speech_wav):
    client = make_client(FAKE_ENV)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TRIGGER s11_no_clip_update BEFORE UPDATE ON clips "
            "BEGIN SELECT RAISE(ABORT, 'worker wrote clips'); END;"
        )
    clip = record(client, speech_wav)
    body = wait_for(client, clip["id"])
    assert body["status"] == "completed", body
    assert client.get(clip["audioUrl"]).content == speech_wav


def test_ac11_disabled_reports_disabled_and_rejects_request(make_client, db_path, speech_wav):
    client = make_client()  # engine off by default
    clip = publish(client, speech_wav)
    body = get_transcription(client, clip["id"]).json()
    assert_transcription_shape(body, clip["id"])
    assert body["status"] == "disabled"
    assert body["text"] is None
    assert_error(
        client.post(f"/api/clips/{clip['id']}/transcription", headers={"X-User-Id": MOCK_USER_ID}),
        503,
        "TRANSCRIPTION_DISABLED",
    )
    assert transcription_rows(db_path) == []  # nothing is enqueued while disabled


def test_ac11_transcription_visibility_and_malformed_ids(make_client, speech_wav):
    client = make_client(FAKE_ENV)
    for bad in ("abc", "clip-0", "clip-01", "123"):
        assert_error(get_transcription(client, bad), 404, "CLIP_NOT_FOUND")
    other = client.post("/api/users", json={"username": "s11_viewer"}).json()["id"]
    up = upload(client, speech_wav)  # slot clip of user 1: private to its owner, like E8
    assert_error(get_transcription(client, up["id"], user_id=other), 404, "CLIP_NOT_FOUND")
    pub = publish(client, speech_wav)  # published clip: visible to everyone
    assert get_transcription(client, pub["id"], user_id=other).status_code == 200


def test_ac11_reset_clears_transcriptions(make_client, db_path, speech_wav):
    client = make_client(FAKE_ENV)
    clip = upload(client, speech_wav)
    wait_for(client, clip["id"])
    assert client.post("/api/test/reset").status_code == 204
    assert transcription_rows(db_path) == []


def test_ac11_openapi_documents_transcription_routes(make_client):
    schema: dict[str, Any] = make_client().get("/openapi.json").json()
    paths = schema["paths"]
    t = paths["/api/clips/{clipId}/transcription"]
    assert {"200", "404", "500"} <= set(t["get"]["responses"])
    assert {"202", "401", "403", "404", "409", "500", "503"} <= set(t["post"]["responses"])
    assert "422" not in t["get"]["responses"] and "422" not in t["post"]["responses"]
    assert "/api/test/transcription-script" not in paths
