# S-11 — Proposed API Contract Additions (contract v3 draft)

> **Status: PROPOSED — pending team approval. Not part of the authoritative contract.**
> `docs/backend-design.md` remains the authoritative API contract and is **not** changed by this
> document. Under AGENTS.md (contract-change rule), these additions are copied into
> `docs/backend-design.md` as a new §12 only after the team has approved and changed the contract.
> Nothing here is implemented or verified.

Design context: `docs/design/S-11.md`. Processing decision: `docs/adr/0003-background-transcription-processing.md`.

## 1. Unchanged contract

- E1–E8 and the v2 resources (§11 of `docs/backend-design.md`), including `POST /api/clips`, keep their
  paths, request bodies, validation order (VR-01, VR-02), response bodies and key sets, status codes, and
  error envelope.
- `GET /api/health` still returns exactly `{"status": "ok"}`; it does not report the transcription
  engine.
- No existing response gains a field. The locked tests in `tests/api/` assert exact key sets for
  E3/E4/E6/E7.
- The creator-entered `transcript` field of `ClipResponse` keeps its meaning (creator-supplied text) and
  is unrelated to the automatic transcription below.

## 2. New endpoints

| # | Method and path | Auth | Success | Errors (precedence order) | AC |
|---|---|---|---|---|---|
| T1 | `GET /api/clips/{clipId}/transcription` | Optional `X-User-Id`; falls back to the mock user, as E8 does | 200 `TranscriptionResponse` | 401 `UNAUTHORIZED` (header present but invalid); 404 `CLIP_NOT_FOUND` (malformed id, unknown id, or a recording/upload slot clip not owned by the caller, using E8's visibility rule; never 422); 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-11.1–11.4, 11.7–11.13 |
| T2 | `POST /api/clips/{clipId}/transcription` | Required `X-User-Id` (mutating endpoint, as in v2) | **202** `TranscriptionResponse` with `status: "pending"`. Creates the job if the clip has none, or resets a `failed` job (`attempts` → 0). No request body. | 401 `UNAUTHORIZED`; 404 `CLIP_NOT_FOUND`; 403 `FORBIDDEN` (not the clip owner); 503 `TRANSCRIPTION_DISABLED` (engine off or not installed); 409 `TRANSCRIPTION_NOT_RETRYABLE` (status is `pending`, `processing`, or `completed`); 500 `STORAGE_FAILED`; 500 `INTERNAL_ERROR` | AC-11.6, AC-11.9 |

`clipId` follows the E8 rule: a plain string parsed by `parse_clip_id`; anything malformed returns 404.

## 3. Schemas

```python
TranscriptionStatus = Literal["pending", "processing", "completed", "failed", "disabled"]

TranscriptionErrorCode = Literal[
    "ENGINE_UNAVAILABLE", "AUDIO_INTEGRITY", "AUDIO_TOO_LONG",
    "AUDIO_DECODE_FAILED", "TIMEOUT", "INFERENCE_FAILED", "INTERRUPTED",
]

class TranscriptionError(CamelModel):
    code: TranscriptionErrorCode
    message: str = Field(min_length=1)

class TranscriptionResponse(CamelModel):
    clip_id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    status: TranscriptionStatus
    text: str | None              # non-null only when completed; "" when no_speech
    no_speech: bool
    language: str | None          # ISO 639-1 code from faster-whisper; null unless completed with speech
    language_probability: float | None = Field(default=None, ge=0, le=1)
    model: str | None
    error: TranscriptionError | None   # non-null only when failed
    attempts: int = Field(ge=0)
    updated_at: datetime | None   # null when no row exists yet
    completed_at: datetime | None
```

Example (camelCase on the wire):

```json
{
  "clipId": "clip-7", "status": "completed", "text": "Hello from Yappify.", "noSpeech": false,
  "language": "en", "languageProbability": 0.97, "model": "base", "error": null,
  "attempts": 1, "updatedAt": "2026-12-11T10:00:05Z", "completedAt": "2026-12-11T10:00:05Z"
}
```

Status reporting rules:

| Stored state | Engine enabled | Engine off / not installed |
|---|---|---|
| no row | `pending`, `attempts: 0`, `updatedAt: null` (backfill will create the row) | `disabled` |
| `pending` / `processing` | as stored | `disabled` |
| `completed` | `completed` | `completed` |
| `failed` | `failed` (T2 allowed for the owner) | `failed` (T2 returns 503) |

Transcription failure messages (shown in the UI):

| `error.code` | `error.message` |
|---|---|
| `ENGINE_UNAVAILABLE` | "The transcription model is not available on this server." |
| `AUDIO_INTEGRITY` | "The stored audio could not be verified for transcription." |
| `AUDIO_TOO_LONG` | "This clip is too long to transcribe." |
| `AUDIO_DECODE_FAILED` | "The audio could not be prepared for transcription." |
| `TIMEOUT` | "Transcription took too long and was stopped." |
| `INFERENCE_FAILED` | "Transcription failed. Please try again." |
| `INTERRUPTED` | "Transcription was interrupted repeatedly and was stopped." |

## 4. Error envelope additions

New `ErrorCode` values, using the existing `{"error": {"code", "message", "details"}}` shape:

| `code` | HTTP | `details` | Message |
|---|---|---|---|
| `TRANSCRIPTION_NOT_RETRYABLE` | 409 | `{"status": "<current status>"}` | "This transcription cannot be retried in its current state." |
| `TRANSCRIPTION_DISABLED` | 503 | null | "Automatic transcription is turned off on this server." |

Existing codes reused: `UNAUTHORIZED`, `FORBIDDEN`, `CLIP_NOT_FOUND`, `STORAGE_FAILED`,
`INTERNAL_ERROR`.

## 5. OpenAPI representation

- T1 and T2 are added under a new `transcriptions` tag, with `response_model=TranscriptionResponse` and
  every error status above listed in `responses=` with `ErrorResponse`.
- The framework 422 for the `clipId` path parameter is removed from T1 and T2, as is already done for
  E8 in `_document_contract_exceptions`.
- `docs/openapi.json` is regenerated deterministically (`sort_keys=True`, `indent=2`).
  `backend/tests/unit/test_openapi_contract.py` gains T1 `{"200", "404", "500"}` and T2
  `{"202", "401", "403", "404", "409", "500", "503"}`.
- The test-mode route `POST /api/test/transcription-script`, which queues scripted fake-engine outcomes,
  exists only when `YAPPIFY_TEST_MODE=1` and `YAPPIFY_TRANSCRIPTION_ENGINE=fake`. It is excluded from
  the schema (`include_in_schema=False`), like `POST /api/test/reset`.

## 6. Data model addition

The `transcriptions` table in `docs/design/S-11.md` §5.1 (additive migration, §5.2). `POST /api/test/reset`
additionally clears `transcriptions`.

## 7. Approval checklist (to be completed by the team)

- [ ] T1 and T2 paths, methods, and status codes
- [ ] `TranscriptionResponse` fields and the response-only `disabled` status
- [ ] New error codes `TRANSCRIPTION_NOT_RETRYABLE` (409) and `TRANSCRIPTION_DISABLED` (503)
- [ ] `transcriptions` table and additive migration
- [ ] Amendment to `docs/backend-design.md` §6 noting PyAV is installed only as an optional
      faster-whisper dependency and is not used for validation
- [ ] Approved by: ______  Date: ______
