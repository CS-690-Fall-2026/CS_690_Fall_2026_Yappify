"""User follow/unfollow and follower/following list endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path as PathParam, Request, Response
from fastapi.responses import JSONResponse

from app import db
from app.db import FollowRecord, UserRecord
from app.deps import (
    PaginationParams,
    build_paginated_response,
    get_pagination,
    require_current_user,
)
from app.errors import ApiError
from app.schemas import ErrorResponse, FollowResponse, PaginatedResponse

router = APIRouter(prefix="/api/users", tags=["follows"])


def _follow_to_response(record: FollowRecord) -> FollowResponse:
    return FollowResponse(
        id=record.id,
        follower_id=record.follower_id,
        followed_id=record.followed_id,
        created_at=record.created_at,  # type: ignore[arg-type]
    )


@router.post(
    "/{userId}/follow",
    status_code=201,
    response_model=FollowResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "Target user not found"},
        409: {"model": ErrorResponse, "description": "Already following this user"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or self-follow"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def follow_user(
    request: Request,
    userId: int = PathParam(..., ge=1, description="Target user ID to follow."),
    current_user: UserRecord = Depends(require_current_user),
) -> JSONResponse:
    """Follow another user as the authenticated X-User-Id."""
    record = db.create_follow(
        request.app.state.db_path,
        follower_id=current_user.id,
        followed_id=userId,
    )
    payload = _follow_to_response(record)
    return JSONResponse(
        status_code=201,
        content=payload.model_dump(mode="json", by_alias=True),
    )


@router.delete(
    "/{userId}/follow",
    status_code=204,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        404: {"model": ErrorResponse, "description": "User or follow relationship not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def unfollow_user(
    request: Request,
    userId: int = PathParam(..., ge=1, description="Target user ID to unfollow."),
    current_user: UserRecord = Depends(require_current_user),
) -> Response:
    """Unfollow another user as the authenticated X-User-Id."""
    removed = db.delete_follow(
        request.app.state.db_path,
        follower_id=current_user.id,
        followed_id=userId,
    )
    if not removed:
        raise ApiError("FOLLOW_NOT_FOUND", 404)
    return Response(status_code=204)


@router.get(
    "/{userId}/followers",
    response_model=PaginatedResponse[FollowResponse],
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_followers(
    request: Request,
    userId: int = PathParam(..., ge=1, description="Target user ID."),
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[FollowResponse]:
    """List paginated followers of a user."""
    records, total = db.list_followers(
        request.app.state.db_path,
        user_id=userId,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_follow_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )


@router.get(
    "/{userId}/following",
    response_model=PaginatedResponse[FollowResponse],
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_following(
    request: Request,
    userId: int = PathParam(..., ge=1, description="Target user ID."),
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[FollowResponse]:
    """List paginated users followed by a user."""
    records, total = db.list_following(
        request.app.state.db_path,
        user_id=userId,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_follow_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )
