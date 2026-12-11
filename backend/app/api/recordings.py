"""Recording endpoints: E6 POST /api/recordings (VR-02) and E7 GET /api/recordings/current."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.requests import ClientDisconnect

from app import audio_validation, db
from app.config import MAX_RECORDING_BYTES
from app.db import ClipRecord, UserRecord
from app.deps import notify_clip_saved, optional_current_user
from app.errors import ApiError
from app.schemas import ErrorResponse, RecordingClipResponse

router = APIRouter(prefix="/api", tags=["recordings"])


async def _read_bounded_body(request: Request, *, limit_bytes: int) -> bytes:
    """Stream request body into memory while enforcing limit_bytes before full buffering."""
    raw_content_length = request.headers.get("content-length")
    if raw_content_length is not None:
        try:
            declared_length = int(raw_content_length)
        except ValueError:
            declared_length = -1
        if declared_length > limit_bytes:
            raise ApiError(
                "FILE_TOO_LARGE",
                413,
                details={"limitBytes": limit_bytes},
            )

    buf = bytearray()
    try:
        async for chunk in request.stream():
            if not chunk:
                continue
            if len(buf) + len(chunk) > limit_bytes:
                raise ApiError(
                    "FILE_TOO_LARGE",
                    413,
                    details={"limitBytes": limit_bytes},
                )
            buf.extend(chunk)
    except ClientDisconnect as exc:
        raise ApiError("UPLOAD_FAILED", 400) from exc

    if not buf:
        raise ApiError("UPLOAD_FAILED", 400)

    return bytes(buf)


def _record_to_recording_response(record: ClipRecord) -> RecordingClipResponse:
    return RecordingClipResponse(
        id=record.clip_id,
        owner_id=record.owner_id,
        status=record.status,
        source="recording",
        mime_type=record.mime_type,  # type: ignore[arg-type]
        duration_seconds=record.duration_seconds,
        byte_size=record.byte_size,
        audio_url=f"/api/clips/{record.clip_id}/audio",
        created_at=record.created_at,  # type: ignore[arg-type]
    )


@router.post(
    "/recordings",
    status_code=201,
    response_model=RecordingClipResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Empty or disconnected recording body"},
        413: {"model": ErrorResponse, "description": "Payload exceeds 52,428,800 bytes"},
        415: {"model": ErrorResponse, "description": "Declared Content-Type is not audio/*"},
        422: {
            "model": ErrorResponse,
            "description": "Invalid audio, unsupported container, or MIME mismatch",
        },
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
        503: {"model": ErrorResponse, "description": "FFprobe/FFmpeg unavailable"},
    },
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "audio/*": {"schema": {"type": "string", "format": "binary"}},
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"}
                },
            },
        },
    },
)
async def post_recording(
    request: Request,
    current_user: UserRecord = Depends(optional_current_user),
) -> JSONResponse:
    """E6: Validate and atomically store a completed audio recording following VR-02."""
    # VR-02 step 1: declared MIME syntax (audio/* or absent/application/octet-stream)
    declared_mime = audio_validation.parse_recording_declared_mime(
        request.headers.get("content-type")
    )

    # VR-02 steps 2-3: bounded streaming size check (50 MiB) + nonempty body
    raw_bytes = await _read_bounded_body(request, limit_bytes=MAX_RECORDING_BYTES)

    # VR-02 steps 4-6: container map, strict decode, MIME compatibility, duration >= 0
    validated = await run_in_threadpool(
        audio_validation.validate_recording_audio,
        raw_bytes,
        declared_mime=declared_mime,
    )

    # VR-02 step 7: atomic replace in recording slot with derived MIME
    record = db.replace_clip(
        request.app.state.db_path,
        owner_id=current_user.id,
        source="recording",
        mime_type=validated.mime_type,
        original_filename=None,
        duration_seconds=float(validated.duration),
        audio=validated.data,
        expected_sha256=validated.sha256,
    )
    notify_clip_saved(request, record.id)  # S-11: after commit; never raises
    payload = _record_to_recording_response(record)
    return JSONResponse(
        status_code=201,
        content=payload.model_dump(mode="json", by_alias=True),
        headers={"Location": "/api/recordings/current"},
    )


@router.get(
    "/recordings/current",
    response_model=RecordingClipResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "No current recording"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_current_recording(
    request: Request,
    current_user: UserRecord = Depends(optional_current_user),
) -> RecordingClipResponse:
    """E7: Retrieve metadata for the current unpublished recording."""
    record = db.get_current_clip(
        request.app.state.db_path,
        owner_id=current_user.id,
        source="recording",
    )
    if record is None:
        raise ApiError("CLIP_NOT_FOUND", 404)
    return _record_to_recording_response(record)
