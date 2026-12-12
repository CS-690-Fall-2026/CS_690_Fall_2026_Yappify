"""FastAPI dependencies for X-User-Id header authentication and pagination."""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass
from typing import TypeVar

from fastapi import Header, Query, Request

from app import db
from app.config import (
    AUTH_USER_HEADER,
    DEFAULT_PAGE,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    MOCK_USER_ID,
    get_ephemeral_user_id,
)
from app.db import UserRecord
from app.errors import ApiError
from app.schemas import PaginatedResponse

T = TypeVar("T")


def _parse_user_id_header(raw_user_id: str) -> str:
    """Return the canonical UUID from the header, rejecting malformed and ephemeral ids."""
    stripped = raw_user_id.strip()
    try:
        user_id = str(uuid.UUID(stripped))
    except ValueError:
        raise ApiError(
            "UNAUTHORIZED",
            401,
            message=f"Invalid {AUTH_USER_HEADER} header; expected a user UUID.",
        ) from None
    if user_id == get_ephemeral_user_id():
        raise ApiError(
            "UNAUTHORIZED",
            401,
            message=f"Invalid {AUTH_USER_HEADER} header; expected a user UUID.",
        )
    return user_id


def require_current_user(
    request: Request,
    x_user_id: str | None = Header(
        default=None,
        alias=AUTH_USER_HEADER,
        description="Authenticated user UUID.",
    ),
) -> UserRecord:
    """Require a valid X-User-Id header matching an existing row in `users`."""
    if x_user_id is None or not x_user_id.strip():
        raise ApiError(
            "UNAUTHORIZED",
            401,
            message=f"Missing or empty {AUTH_USER_HEADER} header.",
        )
    user_id = _parse_user_id_header(x_user_id)
    user = db.get_user(request.app.state.db_path, user_id=user_id)
    if user is None:
        raise ApiError(
            "UNAUTHORIZED",
            401,
            message=f"Unknown user ID in {AUTH_USER_HEADER} header.",
        )
    return user


def viewer_id_or_none(
    request: Request,
    x_user_id: str | None = Header(
        default=None,
        alias=AUTH_USER_HEADER,
        description="Optional viewer UUID; enables per-viewer fields such as `likedByMe`.",
    ),
) -> str | None:
    """Return the validated viewer id, or None when the header is absent.

    Unlike `optional_current_user` this distinguishes "anonymous" from "the demo user", which
    matters for viewer-relative fields: an anonymous reader has not liked anything.
    """
    if x_user_id is None or not x_user_id.strip():
        return None
    return require_current_user(request, x_user_id).id


def optional_current_user(
    request: Request,
    x_user_id: str | None = Header(
        default=None,
        alias=AUTH_USER_HEADER,
        description="Optional user UUID; defaults to the seeded demo user when omitted.",
    ),
) -> UserRecord:
    """Validate X-User-Id if provided; otherwise fall back to the default mock user."""
    if x_user_id is not None:
        return require_current_user(request, x_user_id)
    user = db.get_user(request.app.state.db_path, user_id=MOCK_USER_ID)
    if user is None:
        raise ApiError("STORAGE_FAILED", 500)
    return user


@dataclass(frozen=True)
class PaginationParams:
    """Validated pagination query parameters."""

    page: int
    page_size: int


def get_pagination(
    page: int = Query(
        DEFAULT_PAGE,
        ge=1,
        description="1-based page number.",
    ),
    pageSize: int = Query(
        DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description=f"Number of items per page (1-{MAX_PAGE_SIZE}).",
    ),
) -> PaginationParams:
    """Extract and validate pagination query parameters."""
    return PaginationParams(page=page, page_size=pageSize)


def build_paginated_response(
    items: list[T],
    *,
    pagination: PaginationParams,
    total: int,
) -> PaginatedResponse[T]:
    """Wrap items and totals into the standard PaginatedResponse envelope."""
    total_pages = math.ceil(total / pagination.page_size) if total > 0 else 0
    return PaginatedResponse[T](
        items=items,
        page=pagination.page,
        page_size=pagination.page_size,
        total=total,
        total_pages=total_pages,
    )


def notify_clip_saved(request: Request, clip_id: int) -> None:
    """S-11: queue automatic transcription for a committed clip. Never raises (docs/design/S-11.md §6.1)."""
    service = getattr(request.app.state, "transcription", None)
    if service is not None:
        service.enqueue_after_save(clip_id)
