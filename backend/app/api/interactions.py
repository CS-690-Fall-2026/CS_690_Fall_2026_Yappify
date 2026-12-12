"""Comment and like endpoints for audio clips and users."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path as PathParam, Request, Response
from fastapi.responses import JSONResponse

from app import db
from app.db import CommentRecord, LikeRecord, UserRecord
from app.deps import (
    PaginationParams,
    build_paginated_response,
    get_pagination,
    require_current_user,
)
from app.errors import ApiError
from app.schemas import (
    CommentCreateRequest,
    CommentResponse,
    ErrorResponse,
    LikeImportRequest,
    LikeImportResponse,
    LikeResponse,
    LikeStateResponse,
    PaginatedResponse,
)

comments_router = APIRouter(prefix="/api", tags=["comments"])
likes_router = APIRouter(prefix="/api", tags=["likes"])


def _comment_to_response(record: CommentRecord) -> CommentResponse:
    return CommentResponse(
        id=record.id,
        user_id=record.user_id,
        clip_id=record.clip_id,
        text=record.text,
        created_at=record.created_at,  # type: ignore[arg-type]
    )


def _like_to_response(record: LikeRecord) -> LikeResponse:
    return LikeResponse(
        id=record.id,
        user_id=record.user_id,
        clip_id=record.clip_id,
        created_at=record.created_at,  # type: ignore[arg-type]
    )


def _parse_clip_id_or_404(clip_id: str) -> int:
    numeric_id = db.parse_clip_id(clip_id)
    if numeric_id is None:
        raise ApiError("CLIP_NOT_FOUND", 404)
    return numeric_id


# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

@comments_router.post(
    "/clips/{clipId}/comments",
    status_code=201,
    response_model=CommentResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "Clip not found"},
        422: {"model": ErrorResponse, "description": "Invalid comment payload"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def create_comment(
    request: Request,
    body: CommentCreateRequest,
    clipId: str = PathParam(..., description="Clip identifier (clip-<id>)."),
    current_user: UserRecord = Depends(require_current_user),
) -> JSONResponse:
    """Create a comment on an uploaded clip as the authenticated user."""
    numeric_clip_id = _parse_clip_id_or_404(clipId)
    record = db.create_comment(
        request.app.state.db_path,
        user_id=current_user.id,
        clip_id=numeric_clip_id,
        text=body.text,
    )
    payload = _comment_to_response(record)
    return JSONResponse(
        status_code=201,
        content=payload.model_dump(mode="json", by_alias=True),
        headers={"Location": f"/api/comments/{record.id}"},
    )


@comments_router.get(
    "/clips/{clipId}/comments",
    response_model=PaginatedResponse[CommentResponse],
    responses={
        404: {"model": ErrorResponse, "description": "Clip not found"},
        422: {"model": ErrorResponse, "description": "Invalid pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_clip_comments(
    request: Request,
    clipId: str = PathParam(..., description="Clip identifier (clip-<id>)."),
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[CommentResponse]:
    """Retrieve paginated comments for a specific clip."""
    numeric_clip_id = _parse_clip_id_or_404(clipId)
    records, total = db.list_clip_comments(
        request.app.state.db_path,
        clip_id=numeric_clip_id,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_comment_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )


@comments_router.get(
    "/users/{userId}/comments",
    response_model=PaginatedResponse[CommentResponse],
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_user_comments(
    request: Request,
    userId: str = PathParam(..., description="User UUID."),
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[CommentResponse]:
    """Retrieve paginated comments made by a specific user."""
    records, total = db.list_user_comments(
        request.app.state.db_path,
        user_id=userId,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_comment_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )


@comments_router.delete(
    "/comments/{commentId}",
    status_code=204,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Cannot delete another user's comment"},
        404: {"model": ErrorResponse, "description": "Comment not found"},
        422: {"model": ErrorResponse, "description": "Invalid comment ID"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def delete_comment_by_id(
    request: Request,
    commentId: int = PathParam(..., ge=1, description="Numeric comment ID."),
    current_user: UserRecord = Depends(require_current_user),
) -> Response:
    """Delete a comment created by the authenticated user."""
    db.delete_comment(
        request.app.state.db_path,
        comment_id=commentId,
        user_id=current_user.id,
    )
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Likes
# ---------------------------------------------------------------------------

@likes_router.put(
    "/clips/{clipId}/likes",
    response_model=LikeStateResponse,
    responses={
        200: {"model": LikeStateResponse, "description": "The caller already liked this clip"},
        201: {"model": LikeStateResponse, "description": "The like was created"},
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "Clip not found"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def set_clip_like(
    request: Request,
    clipId: str = PathParam(..., description="Clip identifier (clip-<id>)."),
    current_user: UserRecord = Depends(require_current_user),
) -> JSONResponse:
    """Ensure the authenticated user's like on a clip exists (idempotent)."""
    numeric_clip_id = _parse_clip_id_or_404(clipId)
    _, like_count, created = db.ensure_like(
        request.app.state.db_path,
        user_id=current_user.id,
        clip_id=numeric_clip_id,
    )
    payload = LikeStateResponse(liked_by_me=True, like_count=like_count)
    return JSONResponse(
        status_code=201 if created else 200,
        content=payload.model_dump(mode="json", by_alias=True),
    )


@likes_router.get(
    "/clips/{clipId}/likes",
    response_model=PaginatedResponse[LikeResponse],
    responses={
        404: {"model": ErrorResponse, "description": "Clip not found"},
        422: {"model": ErrorResponse, "description": "Invalid pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_clip_likes(
    request: Request,
    clipId: str = PathParam(..., description="Clip identifier (clip-<id>)."),
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[LikeResponse]:
    """Retrieve paginated likes for a specific clip."""
    numeric_clip_id = _parse_clip_id_or_404(clipId)
    records, total = db.list_clip_likes(
        request.app.state.db_path,
        clip_id=numeric_clip_id,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_like_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )


@likes_router.get(
    "/users/{userId}/likes",
    response_model=PaginatedResponse[LikeResponse],
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_user_likes(
    request: Request,
    userId: str = PathParam(..., description="User UUID."),
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[LikeResponse]:
    """Retrieve paginated likes made by a specific user."""
    records, total = db.list_user_likes(
        request.app.state.db_path,
        user_id=userId,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_like_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )


@likes_router.delete(
    "/likes/{likeId}",
    status_code=204,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Cannot delete another user's like"},
        404: {"model": ErrorResponse, "description": "Like not found"},
        422: {"model": ErrorResponse, "description": "Invalid like ID"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def delete_like_by_id(
    request: Request,
    likeId: int = PathParam(..., ge=1, description="Numeric like ID."),
    current_user: UserRecord = Depends(require_current_user),
) -> Response:
    """Delete a like by ID if owned by the authenticated user."""
    db.delete_like_by_id(
        request.app.state.db_path,
        like_id=likeId,
        user_id=current_user.id,
    )
    return Response(status_code=204)


@likes_router.delete(
    "/clips/{clipId}/likes",
    response_model=LikeStateResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "Clip not found"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def unset_clip_like(
    request: Request,
    clipId: str = PathParam(..., description="Clip identifier (clip-<id>)."),
    current_user: UserRecord = Depends(require_current_user),
) -> LikeStateResponse:
    """Ensure the authenticated user's like on a clip does not exist (idempotent)."""
    numeric_clip_id = _parse_clip_id_or_404(clipId)
    like_count = db.delete_like_by_user_clip(
        request.app.state.db_path,
        user_id=current_user.id,
        clip_id=numeric_clip_id,
    )
    return LikeStateResponse(liked_by_me=False, like_count=like_count)


@likes_router.post(
    "/likes/import",
    response_model=LikeImportResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Ephemeral user id cannot own stored likes"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def import_likes(
    request: Request,
    payload: LikeImportRequest,
    current_user: UserRecord = Depends(require_current_user),
) -> JSONResponse:
    """Store likes a client held while logged out, idempotently, for the current user."""
    numeric_ids: list[int] = []
    for clip_id in payload.clip_ids:
        numeric_id = db.parse_clip_id(clip_id)
        if numeric_id is not None:
            numeric_ids.append(numeric_id)

    created, skipped = db.import_likes(
        request.app.state.db_path,
        user_id=current_user.id,
        clip_ids=numeric_ids,
    )
    response = LikeImportResponse(
        imported=len(created),
        skipped=skipped,
        likes=[_like_to_response(record) for record in created],
    )
    return JSONResponse(
        status_code=200,
        content=response.model_dump(mode="json", by_alias=True),
    )
