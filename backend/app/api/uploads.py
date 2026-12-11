"""Upload endpoints: E3 POST /api/uploads, E4 GET /api/uploads/current, E5 DELETE /api/uploads/current."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.requests import ClientDisconnect

from app import audio_validation, db
from app.config import MAX_UPLOAD_BYTES
from app.db import ClipRecord, UserRecord
from app.deps import notify_clip_saved, optional_current_user
from app.errors import ApiError
from app.schemas import ErrorResponse, UploadClipResponse

router = APIRouter(prefix="/api", tags=["uploads"])

_BOOL_TRUE = frozenset({"true", "1", "yes", "on", "t", "y"})
_BOOL_FALSE = frozenset({"false", "0", "no", "off", "f", "n"})


def _parse_bool_query(raw: str | None) -> tuple[bool, bool]:
    """Parse boolean query param strictly; returns (is_valid, value)."""
    if raw is None:
        return False, False
    normalized = raw.strip().lower()
    if normalized in _BOOL_TRUE:
        return True, True
    if normalized in _BOOL_FALSE:
        return True, False
    return False, False


def _parse_upload_query_vr01_step0(request: Request) -> tuple[str, bool]:
    """Enforce VR-01 step 0 inside the handler before ownership or body reads."""
    fields: list[dict[str, Any]] = []

    raw_file_name = request.query_params.get("fileName")
    sanitized_name: str | None = None
    if raw_file_name is None:
        fields.append(
            {
                "loc": ["query", "fileName"],
                "msg": "Field required",
                "type": "missing",
            }
        )
    elif len(raw_file_name) < 1 or len(raw_file_name) > 255:
        fields.append(
            {
                "loc": ["query", "fileName"],
                "msg": "String length must be between 1 and 255",
                "type": (
                    "string_too_short"
                    if len(raw_file_name) < 1
                    else "string_too_long"
                ),
            }
        )
    else:
        sanitized_name = audio_validation.sanitize_filename(raw_file_name)
        if sanitized_name is None:
            fields.append(
                {
                    "loc": ["query", "fileName"],
                    "msg": "File name must not be blank",
                    "type": "value_error",
                }
            )

    raw_ownership = request.query_params.get("ownershipConfirmed")
    if raw_ownership is None:
        fields.append(
            {
                "loc": ["query", "ownershipConfirmed"],
                "msg": "Field required",
                "type": "missing",
            }
        )
        ownership_confirmed = False
    else:
        valid_bool, ownership_confirmed = _parse_bool_query(raw_ownership)
        if not valid_bool:
            fields.append(
                {
                    "loc": ["query", "ownershipConfirmed"],
                    "msg": "Input should be a valid boolean",
                    "type": "bool_parsing",
                }
            )

    if fields or sanitized_name is None:
        raise ApiError("VALIDATION_ERROR", 422, details={"fields": fields})

    return sanitized_name, ownership_confirmed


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


def _record_to_upload_response(record: ClipRecord) -> UploadClipResponse:
    assert record.original_filename is not None
    return UploadClipResponse(
        id=record.clip_id,
        owner_id=record.owner_id,
        status=record.status,
        source="upload",
        mime_type=record.mime_type,  # type: ignore[arg-type]
        file_name=record.original_filename,
        duration_seconds=record.duration_seconds,
        byte_size=record.byte_size,
        audio_url=f"/api/clips/{record.clip_id}/audio",
        created_at=record.created_at,  # type: ignore[arg-type]
    )


@router.post(
    "/uploads",
    status_code=201,
    response_model=UploadClipResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Empty or disconnected upload body"},
        413: {"model": ErrorResponse, "description": "Payload exceeds 20,971,520 bytes"},
        415: {"model": ErrorResponse, "description": "Unsupported declared format"},
        422: {
            "model": ErrorResponse,
            "description": "Validation, ownership, invalid audio, or duration limit error",
        },
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
        503: {"model": ErrorResponse, "description": "FFprobe/FFmpeg unavailable"},
    },
    openapi_extra={
        "parameters": [
            {
                "name": "fileName",
                "in": "query",
                "required": True,
                "schema": {"type": "string", "minLength": 1, "maxLength": 255},
            },
            {
                "name": "ownershipConfirmed",
                "in": "query",
                "required": True,
                "schema": {"type": "boolean"},
            },
        ],
        "requestBody": {
            "required": True,
            "content": {
                "audio/mpeg": {"schema": {"type": "string", "format": "binary"}},
                "audio/wav": {"schema": {"type": "string", "format": "binary"}},
                "audio/mp4": {"schema": {"type": "string", "format": "binary"}},
                "application/octet-stream": {
                    "schema": {"type": "string", "format": "binary"}
                },
            },
        },
    },
)
async def post_upload(
    request: Request,
    current_user: UserRecord = Depends(optional_current_user),
) -> JSONResponse:
    """E3: Validate and atomically store an uploaded audio clip following VR-01."""
    # VR-01 step 0: request shape (before ownership or body read)
    file_name, ownership_confirmed = _parse_upload_query_vr01_step0(request)

    # VR-01 step 1: ownership confirmation (before body read)
    if not ownership_confirmed:
        raise ApiError("OWNERSHIP_NOT_CONFIRMED", 422)

    # VR-01 step 2: declared extension and Content-Type
    declared_format, normalized_mime = audio_validation.validate_upload_declared_format(
        file_name,
        request.headers.get("content-type"),
    )

    # VR-01 steps 3-4: bounded streaming size check + nonempty body
    raw_bytes = await _read_bounded_body(request, limit_bytes=MAX_UPLOAD_BYTES)

    # VR-01 steps 5-6: ffprobe container match, strict ffmpeg decode, exact duration <= 60 s
    validated = await run_in_threadpool(
        audio_validation.validate_upload_audio,
        raw_bytes,
        declared_format=declared_format,
        normalized_mime=normalized_mime,
    )

    # VR-01 step 7: single atomic transaction with SHA-256 read-back verification
    record = db.replace_clip(
        request.app.state.db_path,
        owner_id=current_user.id,
        source="upload",
        mime_type=validated.mime_type,
        original_filename=file_name,
        duration_seconds=float(validated.duration),
        audio=validated.data,
        expected_sha256=validated.sha256,
    )
    notify_clip_saved(request, record.id)  # S-11: after commit; never raises
    payload = _record_to_upload_response(record)
    return JSONResponse(
        status_code=201,
        content=payload.model_dump(mode="json", by_alias=True),
        headers={"Location": "/api/uploads/current"},
    )


@router.get(
    "/uploads/current",
    response_model=UploadClipResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "No current upload"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_current_upload(
    request: Request,
    current_user: UserRecord = Depends(optional_current_user),
) -> UploadClipResponse:
    """E4: Retrieve metadata for the current unpublished upload."""
    record = db.get_current_clip(
        request.app.state.db_path,
        owner_id=current_user.id,
        source="upload",
    )
    if record is None:
        raise ApiError("CLIP_NOT_FOUND", 404)
    return _record_to_upload_response(record)


@router.delete(
    "/uploads/current",
    status_code=204,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid X-User-Id header"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def delete_current_upload(
    request: Request,
    current_user: UserRecord = Depends(optional_current_user),
) -> Response:
    """E5: Idempotently remove the current upload without disturbing recordings."""
    db.delete_current_clip(
        request.app.state.db_path,
        owner_id=current_user.id,
        source="upload",
    )
    return Response(status_code=204)
