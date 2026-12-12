"""Audio clips endpoints: upload (<=60s), list all/by-user, retrieve, delete, and stream audio."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Path as PathParam, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app import audio_validation, db
from app.config import MAX_UPLOAD_BYTES
from app.db import ClipRecord, UserRecord
from app.deps import (
    PaginationParams,
    build_paginated_response,
    get_pagination,
    notify_clip_saved,
    optional_current_user,
    require_current_user,
    viewer_id_or_none,
)
from app.errors import ApiError
from app.schemas import ClipResponse, ErrorResponse, PaginatedResponse

router = APIRouter(prefix="/api", tags=["clips"])

_UPLOAD_READ_CHUNK_BYTES = 65_536
_RANGE_HEADER_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


def _parse_byte_range(raw: str, size: int) -> tuple[int, int] | None:
    """Parse a single `Range: bytes=…` header into inclusive offsets.

    Returns None for an absent, malformed, multi-range, or unsatisfiable header, so the
    caller falls back to the complete body with 200 (docs/backend-design.md §11).
    """
    if size <= 0:
        return None
    match = _RANGE_HEADER_RE.fullmatch(raw.strip())
    if match is None:
        return None
    start_raw, end_raw = match.group(1), match.group(2)
    if start_raw == "" and end_raw == "":
        return None
    if start_raw == "":
        suffix = int(end_raw)
        if suffix <= 0:
            return None
        return max(size - suffix, 0), size - 1
    start = int(start_raw)
    if start >= size:
        return None
    if end_raw == "":
        return start, size - 1
    end = int(end_raw)
    if end < start:
        return None
    return start, min(end, size - 1)


def _clip_to_response(
    record: ClipRecord,
    summary: tuple[int, int, bool] = (0, 0, False),
) -> ClipResponse:
    assert record.title is not None
    assert record.original_filename is not None
    like_count, comment_count, liked_by_me = summary
    return ClipResponse(
        id=record.clip_id,
        owner_id=record.owner_id,
        title=record.title,
        description=record.description,
        transcript=record.transcript,
        mime_type=record.mime_type,  # type: ignore[arg-type]
        file_name=record.original_filename,
        duration_seconds=record.duration_seconds,
        byte_size=record.byte_size,
        audio_url=f"/api/clips/{record.clip_id}/audio",
        created_at=record.created_at,  # type: ignore[arg-type]
        like_count=like_count,
        comment_count=comment_count,
        liked_by_me=liked_by_me,
    )


def _summaries(
    db_path: Path,
    records: Sequence[ClipRecord],
    viewer_id: str | None,
) -> dict[int, tuple[int, int, bool]]:
    return db.clip_interaction_summary(
        db_path,
        clip_ids=[record.id for record in records],
        viewer_id=viewer_id,
    )


async def _read_upload_file_bounded(file: UploadFile, *, limit_bytes: int) -> bytes:
    """Read an uploaded multipart file into memory up to limit_bytes."""
    buf = bytearray()
    while True:
        chunk = await file.read(_UPLOAD_READ_CHUNK_BYTES)
        if not chunk:
            break
        if len(buf) + len(chunk) > limit_bytes:
            raise ApiError(
                "FILE_TOO_LARGE",
                413,
                details={"limitBytes": limit_bytes},
            )
        buf.extend(chunk)
    if not buf:
        raise ApiError("UPLOAD_FAILED", 400)
    return bytes(buf)


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


@router.post(
    "/clips",
    status_code=201,
    response_model=ClipResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Empty upload file"},
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        413: {"model": ErrorResponse, "description": "Payload exceeds 20,971,520 bytes"},
        415: {"model": ErrorResponse, "description": "Unsupported audio format"},
        422: {
            "model": ErrorResponse,
            "description": "Validation error, invalid audio, or duration > 60 seconds",
        },
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
        503: {"model": ErrorResponse, "description": "FFprobe/FFmpeg unavailable"},
    },
)
async def upload_clip(
    request: Request,
    file: UploadFile = File(..., description="Audio file (.mp3, .wav, or .m4a, max 60 seconds)"),
    title: str = Form(..., min_length=1, max_length=200, description="Clip title"),
    description: str | None = Form(None, max_length=2000, description="Optional clip description"),
    transcript: str | None = Form(None, max_length=20000, description="Optional clip transcript"),
    current_user: UserRecord = Depends(require_current_user),
) -> JSONResponse:
    """Upload a new audio clip with metadata and enforce the 60-second duration limit."""
    clean_title = title.strip()
    if not clean_title:
        raise ApiError(
            "VALIDATION_ERROR",
            422,
            details={
                "fields": [
                    {
                        "loc": ["body", "title"],
                        "msg": "Title must not be blank",
                        "type": "value_error",
                    }
                ]
            },
        )

    sanitized_name = audio_validation.sanitize_filename(file.filename or "")
    if sanitized_name is None:
        raise ApiError(
            "VALIDATION_ERROR",
            422,
            details={
                "fields": [
                    {
                        "loc": ["body", "file"],
                        "msg": "File name must not be blank",
                        "type": "value_error",
                    }
                ]
            },
        )

    declared_format, normalized_mime = audio_validation.validate_upload_declared_format(
        sanitized_name,
        file.content_type,
    )

    raw_bytes = await _read_upload_file_bounded(file, limit_bytes=MAX_UPLOAD_BYTES)

    validated = await run_in_threadpool(
        audio_validation.validate_upload_audio,
        raw_bytes,
        declared_format=declared_format,
        normalized_mime=normalized_mime,
    )

    record = db.create_clip(
        request.app.state.db_path,
        user_id=current_user.id,
        title=clean_title,
        description=_normalize_optional_text(description),
        transcript=_normalize_optional_text(transcript),
        mime_type=validated.mime_type,
        original_filename=sanitized_name,
        duration_seconds=float(validated.duration),
        audio=validated.data,
        expected_sha256=validated.sha256,
    )
    notify_clip_saved(request, record.id)  # S-11: after commit; never raises
    payload = _clip_to_response(record)
    return JSONResponse(
        status_code=201,
        content=payload.model_dump(mode="json", by_alias=True),
        headers={"Location": f"/api/clips/{record.clip_id}"},
    )


@router.get(
    "/clips",
    response_model=PaginatedResponse[ClipResponse],
    responses={
        422: {"model": ErrorResponse, "description": "Invalid pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_all_clips(
    request: Request,
    pagination: PaginationParams = Depends(get_pagination),
    viewer_id: str | None = Depends(viewer_id_or_none),
) -> PaginatedResponse[ClipResponse]:
    """Retrieve all uploaded audio clips, newest first, with pagination.

    Sending `X-User-Id` fills `likedByMe`; counts are always present.
    """
    records, total = db.list_clips(
        request.app.state.db_path,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    summaries = _summaries(request.app.state.db_path, records, viewer_id)
    return build_paginated_response(
        [_clip_to_response(r, summaries.get(r.id, (0, 0, False))) for r in records],
        pagination=pagination,
        total=total,
    )


@router.get(
    "/users/{userId}/clips",
    response_model=PaginatedResponse[ClipResponse],
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_user_clips(
    request: Request,
    userId: str = PathParam(..., description="User UUID."),
    pagination: PaginationParams = Depends(get_pagination),
    viewer_id: str | None = Depends(viewer_id_or_none),
) -> PaginatedResponse[ClipResponse]:
    """Retrieve all audio clips uploaded by a specific user, newest first, with pagination."""
    records, total = db.list_clips(
        request.app.state.db_path,
        page=pagination.page,
        page_size=pagination.page_size,
        user_id=userId,
    )
    summaries = _summaries(request.app.state.db_path, records, viewer_id)
    return build_paginated_response(
        [_clip_to_response(r, summaries.get(r.id, (0, 0, False))) for r in records],
        pagination=pagination,
        total=total,
    )


@router.get(
    "/clips/{clipId}",
    response_model=ClipResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Clip not found"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_clip_metadata(
    request: Request,
    clipId: str = PathParam(
        ...,
        description="Clip identifier formatted as clip-<positive_int>.",
    ),
    viewer_id: str | None = Depends(viewer_id_or_none),
) -> ClipResponse:
    """Retrieve metadata for a specific uploaded audio clip."""
    numeric_id = db.parse_clip_id(clipId)
    if numeric_id is None:
        raise ApiError("CLIP_NOT_FOUND", 404)

    record = db.get_clip(request.app.state.db_path, clip_id=numeric_id)
    if record is None:
        raise ApiError("CLIP_NOT_FOUND", 404)
    summary = db.clip_interaction_summary(
        request.app.state.db_path, clip_ids=[record.id], viewer_id=viewer_id
    ).get(record.id, (0, 0, False))
    return _clip_to_response(record, summary)


@router.delete(
    "/clips/{clipId}",
    status_code=204,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Cannot delete another user's clip"},
        404: {"model": ErrorResponse, "description": "Clip not found"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def delete_clip_by_id(
    request: Request,
    clipId: str = PathParam(
        ...,
        description="Clip identifier formatted as clip-<positive_int>.",
    ),
    current_user: UserRecord = Depends(require_current_user),
) -> Response:
    """Delete an uploaded audio clip owned by the authenticated user."""
    numeric_id = db.parse_clip_id(clipId)
    if numeric_id is None:
        raise ApiError("CLIP_NOT_FOUND", 404)

    db.delete_clip(
        request.app.state.db_path,
        clip_id=numeric_id,
        user_id=current_user.id,
    )
    return Response(status_code=204)


@router.get(
    "/clips/{clipId}/audio",
    response_class=Response,
    responses={
        200: {
            "description": "Complete original audio bytes",
            "content": {
                "audio/*": {
                    "schema": {"type": "string", "format": "binary"},
                }
            },
        },
        206: {
            "description": "Partial bytes for a single satisfiable Range request",
            "content": {
                "audio/*": {
                    "schema": {"type": "string", "format": "binary"},
                }
            },
        },
        401: {"model": ErrorResponse, "description": "Invalid X-User-Id header"},
        404: {
            "model": ErrorResponse,
            "description": "Malformed, unknown, or non-owned clipId",
        },
        500: {
            "model": ErrorResponse,
            "description": "Storage integrity or internal error",
        },
    },
)
def get_clip_audio(
    request: Request,
    clipId: str = PathParam(
        ...,
        description="Clip identifier formatted as clip-<positive_int>; invalid or unknown IDs return 404 CLIP_NOT_FOUND.",
    ),
    current_user: UserRecord = Depends(optional_current_user),
) -> Response:
    """E8: Serve complete original audio bytes after SHA-256 verification."""
    numeric_id = db.parse_clip_id(clipId)
    if numeric_id is None:
        raise ApiError("CLIP_NOT_FOUND", 404)

    clip_audio = db.get_clip_audio(
        request.app.state.db_path,
        clip_id=numeric_id,
        owner_id=current_user.id,
    )
    if clip_audio is None:
        raise ApiError("CLIP_NOT_FOUND", 404)

    body = clip_audio.audio
    total = len(body)
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "no-store"}
    byte_range = _parse_byte_range(request.headers.get("range", ""), total)
    if byte_range is not None:
        start, end = byte_range
        chunk = body[start : end + 1]
        return Response(
            content=chunk,
            status_code=206,
            media_type=clip_audio.mime_type,
            headers={
                **headers,
                "Content-Length": str(len(chunk)),
                "Content-Range": f"bytes {start}-{end}/{total}",
            },
        )
    return Response(
        content=body,
        status_code=200,
        media_type=clip_audio.mime_type,
        headers={**headers, "Content-Length": str(total)},
    )
