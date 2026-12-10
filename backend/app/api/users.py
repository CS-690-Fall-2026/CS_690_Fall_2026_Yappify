"""User management endpoints (POST, GET, PATCH, DELETE, and login under /api/users)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path as PathParam, Request, Response
from fastapi.responses import JSONResponse

from app import db
from app.db import UserRecord
from app.deps import (
    PaginationParams,
    build_paginated_response,
    get_pagination,
    require_current_user,
)
from app.errors import ApiError
from app.schemas import (
    ErrorResponse,
    PaginatedResponse,
    UserCreateRequest,
    UserLoginRequest,
    UserResponse,
    UserUpdateRequest,
)

router = APIRouter(prefix="/api/users", tags=["users"])


def _user_to_response(user: UserRecord) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        created_at=user.created_at,  # type: ignore[arg-type]
        last_login_at=user.last_login_at,  # type: ignore[arg-type]
    )


@router.post(
    "",
    status_code=201,
    response_model=UserResponse,
    responses={
        409: {"model": ErrorResponse, "description": "Username already exists"},
        422: {"model": ErrorResponse, "description": "Invalid user payload"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def create_user(request: Request, body: UserCreateRequest) -> JSONResponse:
    """Create (register) a new user with an autoincrement integer ID."""
    user = db.create_user(
        request.app.state.db_path,
        username=body.username,
        display_name=body.display_name,
    )
    payload = _user_to_response(user)
    return JSONResponse(
        status_code=201,
        content=payload.model_dump(mode="json", by_alias=True),
        headers={"Location": f"/api/users/{user.id}"},
    )


@router.post(
    "/login",
    response_model=UserResponse,
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid login payload"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def login_user(request: Request, body: UserLoginRequest) -> UserResponse:
    """Log in an existing user by username or userId and update lastLoginAt."""
    db_path = request.app.state.db_path
    if body.username is not None and body.user_id is not None:
        existing = db.get_user(db_path, user_id=body.user_id)
        if existing is None or existing.username != body.username:
            raise ApiError("USER_NOT_FOUND", 404)
    user = db.record_user_login(
        db_path,
        username=body.username,
        user_id=body.user_id,
    )
    if user is None:
        raise ApiError("USER_NOT_FOUND", 404)
    return _user_to_response(user)


@router.get(
    "",
    response_model=PaginatedResponse[UserResponse],
    responses={
        422: {"model": ErrorResponse, "description": "Invalid pagination parameters"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def list_users(
    request: Request,
    pagination: PaginationParams = Depends(get_pagination),
) -> PaginatedResponse[UserResponse]:
    """List users with pagination."""
    records, total = db.list_users(
        request.app.state.db_path,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    return build_paginated_response(
        [_user_to_response(r) for r in records],
        pagination=pagination,
        total=total,
    )


@router.get(
    "/{userId}",
    response_model=UserResponse,
    responses={
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_user_by_id(
    request: Request,
    userId: int = PathParam(..., ge=1, description="Autoincrement user ID."),
) -> UserResponse:
    """Retrieve a user profile by user ID."""
    user = db.get_user(request.app.state.db_path, user_id=userId)
    if user is None:
        raise ApiError("USER_NOT_FOUND", 404)
    return _user_to_response(user)


@router.patch(
    "/{userId}",
    response_model=UserResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Cannot update another user"},
        404: {"model": ErrorResponse, "description": "User not found"},
        409: {"model": ErrorResponse, "description": "Username already taken"},
        422: {"model": ErrorResponse, "description": "Invalid user ID or update payload"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def patch_user(
    request: Request,
    body: UserUpdateRequest,
    userId: int = PathParam(..., ge=1, description="Autoincrement user ID."),
    current_user: UserRecord = Depends(require_current_user),
) -> UserResponse:
    """Update a user's username or display name (requires matching X-User-Id)."""
    target = db.get_user(request.app.state.db_path, user_id=userId)
    if target is None:
        raise ApiError("USER_NOT_FOUND", 404)
    if current_user.id != userId:
        raise ApiError("FORBIDDEN", 403, message="You can only update your own account.")

    updated = db.update_user(
        request.app.state.db_path,
        user_id=userId,
        username=body.username,
        display_name=body.display_name,
    )
    if updated is None:
        raise ApiError("USER_NOT_FOUND", 404)
    return _user_to_response(updated)


@router.delete(
    "/{userId}",
    status_code=204,
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid X-User-Id header"},
        403: {"model": ErrorResponse, "description": "Cannot delete another user"},
        404: {"model": ErrorResponse, "description": "User not found"},
        422: {"model": ErrorResponse, "description": "Invalid user ID"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def delete_user_by_id(
    request: Request,
    userId: int = PathParam(..., ge=1, description="Autoincrement user ID."),
    current_user: UserRecord = Depends(require_current_user),
) -> Response:
    """Delete a user account (requires matching X-User-Id)."""
    target = db.get_user(request.app.state.db_path, user_id=userId)
    if target is None:
        raise ApiError("USER_NOT_FOUND", 404)
    if current_user.id != userId:
        raise ApiError("FORBIDDEN", 403, message="You can only delete your own account.")

    deleted = db.delete_user(request.app.state.db_path, user_id=userId)
    if not deleted:
        raise ApiError("USER_NOT_FOUND", 404)
    return Response(status_code=204)
