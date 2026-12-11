"""System endpoints: E1 health check, E2 current user, and test-mode DB reset."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from app import audio_validation, db, seed
from app.db import UserRecord
from app.deps import optional_current_user
from app.schemas import CurrentUserResponse, ErrorResponse, HealthResponse

router = APIRouter(prefix="/api", tags=["system"])
test_router = APIRouter(prefix="/api", include_in_schema=False)


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
        503: {"model": ErrorResponse, "description": "FFprobe/FFmpeg unavailable"},
    },
)
def get_health(request: Request) -> HealthResponse:
    """E1: Verify SQLite database connectivity and FFprobe/FFmpeg availability."""
    db.check_health(request.app.state.db_path)
    audio_validation.check_decoders_available()
    return HealthResponse(status="ok")


@router.get(
    "/users/me",
    response_model=CurrentUserResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid X-User-Id header"},
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_current_user(
    current_user: UserRecord = Depends(optional_current_user),
) -> CurrentUserResponse:
    """E2: Return the current user (from X-User-Id header or server-owned mock user)."""
    return CurrentUserResponse(id=current_user.id, display_name=current_user.display_name)


@test_router.post(
    "/test/reset",
    status_code=204,
    include_in_schema=False,
)
def reset_test_database(request: Request) -> Response:
    """Test-only route (YAPPIFY_TEST_MODE=1): clear clips, drop transcription state, and re-seed the fixtures."""
    service = getattr(request.app.state, "transcription", None)
    if service is not None:
        service.abandon_current()  # S-11: an in-flight job must not outlive the reset
        clear_script = getattr(service.engine, "clear", None)  # fake engine only
        if callable(clear_script):
            clear_script()
    db.reset_db(request.app.state.db_path)
    seed.ensure_demo_content(request.app.state.db_path)
    return Response(status_code=204)
