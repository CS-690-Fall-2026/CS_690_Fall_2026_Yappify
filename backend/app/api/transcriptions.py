"""S-11 automatic transcription endpoints T1/T2 (docs/design/S-11-api-contract-proposal.md §2).

Routes map stored state to responses and never import the engine or run inference.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from fastapi import Path as PathParam
from fastapi.responses import JSONResponse

from app import db
from app.db import TranscriptionRecord, UserRecord
from app.deps import optional_current_user, require_current_user
from app.errors import ApiError
from app.schemas import (
    ErrorResponse,
    FakeTranscriptionScript,
    TranscriptionFailure,
    TranscriptionResponse,
)

router = APIRouter(prefix="/api", tags=["transcriptions"])
test_router = APIRouter(prefix="/api", include_in_schema=False)

TRANSCRIPTION_ERROR_MESSAGES: dict[str, str] = {
    "ENGINE_UNAVAILABLE": "The transcription model is not available on this server.",
    "AUDIO_INTEGRITY": "The stored audio could not be verified for transcription.",
    "AUDIO_TOO_LONG": "This clip is too long to transcribe.",
    "AUDIO_DECODE_FAILED": "The audio could not be prepared for transcription.",
    "TIMEOUT": "Transcription took too long and was stopped.",
    "INFERENCE_FAILED": "Transcription failed. Please try again.",
    "INTERRUPTED": "Transcription was interrupted repeatedly and was stopped.",
}

_CLIP_ID_PARAM = PathParam(
    ...,
    description="Clip identifier formatted as clip-<positive_int>; invalid or unknown IDs return 404 CLIP_NOT_FOUND.",
)


def _visible_clip_owner(request: Request, clip_id: str, viewer: UserRecord) -> tuple[int, int]:
    """Return (numeric id, owner id) for a clip the viewer may see (E8 rule), else 404."""
    numeric_id = db.parse_clip_id(clip_id)
    if numeric_id is None:
        raise ApiError("CLIP_NOT_FOUND", 404)
    owner = db.get_visible_clip_owner(request.app.state.db_path, clip_id=numeric_id, viewer_id=viewer.id)
    if owner is None:
        raise ApiError("CLIP_NOT_FOUND", 404)
    return numeric_id, owner


def _to_response(clip_id: int, record: TranscriptionRecord | None, *, enabled: bool) -> TranscriptionResponse:
    """Apply the status reporting rules (contract proposal §3)."""
    public_id = db.format_clip_id(clip_id)
    terminal = record is not None and record.status in ("completed", "failed")
    if not enabled and not terminal:
        # Never report a pending state that cannot finish (docs/design/S-11.md §6.7).
        return TranscriptionResponse(
            clip_id=public_id, status="disabled", text=None, no_speech=False, language=None,
            language_probability=None, model=None, error=None,
            attempts=record.attempts if record is not None else 0,
            updated_at=record.updated_at if record is not None else None, completed_at=None,
        )
    if record is None:
        # The enabled worker's backfill creates the row shortly.
        return TranscriptionResponse(
            clip_id=public_id, status="pending", text=None, no_speech=False, language=None,
            language_probability=None, model=None, error=None, attempts=0, updated_at=None,
            completed_at=None,
        )
    completed = record.status == "completed"
    failure = None
    if record.status == "failed":
        code = record.error_code or "INFERENCE_FAILED"
        failure = TranscriptionFailure(
            code=code,  # type: ignore[arg-type]
            message=TRANSCRIPTION_ERROR_MESSAGES.get(code, TRANSCRIPTION_ERROR_MESSAGES["INFERENCE_FAILED"]),
        )
    return TranscriptionResponse(
        clip_id=public_id,
        status=record.status,  # type: ignore[arg-type]
        text=(record.text or "") if completed else None,
        no_speech=bool(record.no_speech) if completed else False,
        language=record.language if completed else None,
        language_probability=record.language_probability if completed else None,
        model=record.model if completed else None,
        error=failure,
        attempts=record.attempts,
        updated_at=record.updated_at,
        completed_at=record.completed_at if completed else None,
    )


@router.get(
    "/clips/{clipId}/transcription",
    response_model=TranscriptionResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "Clip not found or not visible"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_clip_transcription(
    request: Request,
    clipId: str = _CLIP_ID_PARAM,
    current_user: UserRecord = Depends(optional_current_user),
) -> TranscriptionResponse:
    """T1: Automatic transcription state of a clip (separate from the creator-entered transcript)."""
    numeric_id, _owner = _visible_clip_owner(request, clipId, current_user)
    service = request.app.state.transcription
    record = db.get_transcription(request.app.state.db_path, clip_id=numeric_id)
    return _to_response(numeric_id, record, enabled=service.enabled)


@router.post(
    "/clips/{clipId}/transcription",
    status_code=202,
    response_model=TranscriptionResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Not the clip owner"},
        404: {"model": ErrorResponse, "description": "Clip not found or not visible"},
        409: {"model": ErrorResponse, "description": "Transcription is pending, processing or completed"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
        503: {"model": ErrorResponse, "description": "Automatic transcription is turned off"},
    },
)
def request_clip_transcription(
    request: Request,
    clipId: str = _CLIP_ID_PARAM,
    current_user: UserRecord = Depends(require_current_user),
) -> JSONResponse:
    """T2: Queue a transcription for a clip without one, or retry a failed one (owner only)."""
    numeric_id, owner = _visible_clip_owner(request, clipId, current_user)
    if owner != current_user.id:
        raise ApiError("FORBIDDEN", 403)
    service = request.app.state.transcription
    if not service.enabled:
        raise ApiError("TRANSCRIPTION_DISABLED", 503)
    record, conflict = service.request(numeric_id)
    if conflict is not None:
        raise ApiError("TRANSCRIPTION_NOT_RETRYABLE", 409, details={"status": conflict})
    if record is None:  # the clip was deleted between the visibility check and the insert
        raise ApiError("CLIP_NOT_FOUND", 404)
    payload = _to_response(numeric_id, record, enabled=True)
    return JSONResponse(status_code=202, content=payload.model_dump(mode="json", by_alias=True))


@test_router.post("/test/transcription-script", status_code=204, include_in_schema=False)
def script_fake_transcriptions(request: Request, body: FakeTranscriptionScript) -> Response:
    """Test-only (YAPPIFY_TEST_MODE=1 with the fake engine): queue scripted outcomes, one per job."""
    from app.transcription.fake import FakeOutcome

    engine = request.app.state.transcription.engine
    engine.script(
        [
            FakeOutcome(
                text=item.text,
                no_speech=item.no_speech,
                language=item.language,
                language_probability=item.language_probability,
                fail_with=item.fail_with,
                delay_seconds=item.delay_seconds,
            )
            for item in body.outcomes
        ]
    )
    return Response(status_code=204)
