"""System endpoints: E1 health check, E2 current user, and test-mode DB reset."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app import audio_validation, db
from app.errors import ApiError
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
        500: {"model": ErrorResponse, "description": "Storage or internal error"},
    },
)
def get_current_user(request: Request) -> CurrentUserResponse:
    """E2: Return the server-owned mock current user."""
    user = db.get_user(request.app.state.db_path)
    if user is None:
        raise ApiError("STORAGE_FAILED", 500)
    return CurrentUserResponse(id=user.id, display_name=user.display_name)


@test_router.post(
    "/test/reset",
    status_code=204,
    include_in_schema=False,
)
def reset_test_database(request: Request) -> Response:
    """Test-only route (YAPPIFY_TEST_MODE=1): clear clips and re-seed default user."""
    db.reset_db(request.app.state.db_path)
    return Response(status_code=204)
