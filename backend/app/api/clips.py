"""Shared audio delivery endpoint: E8 GET /api/clips/{clipId}/audio."""

from __future__ import annotations

from fastapi import APIRouter, Path as PathParam, Request, Response

from app import db
from app.errors import ApiError
from app.schemas import ErrorResponse

router = APIRouter(prefix="/api", tags=["clips"])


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
) -> Response:
    """E8: Serve complete original audio bytes after SHA-256 verification."""
    numeric_id = db.parse_clip_id(clipId)
    if numeric_id is None:
        raise ApiError("CLIP_NOT_FOUND", 404)

    clip_audio = db.get_clip_audio(
        request.app.state.db_path,
        clip_id=numeric_id,
    )
    if clip_audio is None:
        raise ApiError("CLIP_NOT_FOUND", 404)

    return Response(
        content=clip_audio.audio,
        status_code=200,
        media_type=clip_audio.mime_type,
        headers={
            "Content-Length": str(clip_audio.byte_size),
            "Cache-Control": "no-store",
        },
    )
