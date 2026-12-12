"""FastAPI application factory, Swagger/OpenAPI wiring, exception handlers, and test-fault hook."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from app import audio_validation, db, seed
from app.api.clips import router as clips_router
from app.api.follows import router as follows_router
from app.api.interactions import comments_router, likes_router
from app.api.recordings import router as recordings_router
from app.api.system import router as system_router
from app.api.system import test_router as test_system_router
from app.api.transcriptions import router as transcriptions_router
from app.api.transcriptions import test_router as test_transcriptions_router
from app.api.uploads import router as uploads_router
from app.api.users import router as users_router
from app.config import Settings, load_settings
from app.errors import error_response, register_exception_handlers
from app.transcription import build_engine
from app.transcription.fake import FakeEngine
from app.transcription.service import TranscriptionService

TEST_FAULT_HEADER = "X-Test-Fault"

OPENAPI_TAGS = [
    {"name": "users", "description": "User account management (POST, GET, PATCH, DELETE, and login)."},
    {"name": "follows", "description": "Follow and unfollow relationships between users."},
    {"name": "clips", "description": "Audio clip upload (<=60s), listing, retrieval, deletion, and audio streaming."},
    {"name": "comments", "description": "Comments on audio clips."},
    {"name": "likes", "description": "Likes on audio clips."},
    {"name": "uploads", "description": "Legacy single-slot unpublished upload endpoints (S-7)."},
    {"name": "recordings", "description": "Legacy single-slot unpublished recording endpoints (S-1)."},
    {"name": "system", "description": "Health check and mock current user endpoints."},
    {
        "name": "transcriptions",
        "description": "Automatic speech-to-text transcription of clips (S-11, local faster-whisper).",
    },
]


def _register_test_fault_middleware(app: FastAPI) -> None:
    """Install X-Test-Fault injection middleware when YAPPIFY_TEST_MODE=1."""

    @app.middleware("http")
    async def test_fault_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        fault = request.headers.get(TEST_FAULT_HEADER, "").strip().lower()
        if fault == "storage_failed":
            return error_response("STORAGE_FAILED", 500)
        if fault == "internal_error":
            return error_response("INTERNAL_ERROR", 500)
        return await call_next(request)


def _document_contract_exceptions(app: FastAPI) -> None:
    """Align the generated schema with handler validation where FastAPI over-declares."""
    generated = app.openapi

    def openapi_without_unreachable_422() -> dict[str, object]:
        schema = generated()
        paths = schema.get("paths", {})
        for path in ("/api/clips/{clipId}/audio", "/api/clips/{clipId}"):
            responses = paths.get(path, {}).get("get", {}).get("responses", {})
            responses.pop("422", None)
        # S-11 T1/T2: a malformed clipId is 404 CLIP_NOT_FOUND, never 422.
        for method in ("get", "post"):
            responses = paths.get("/api/clips/{clipId}/transcription", {}).get(method, {}).get("responses", {})
            responses.pop("422", None)
        # Same rule for the idempotent like sub-resource (§11, "Idempotent like state").
        for method in ("put", "delete"):
            responses = paths.get("/api/clips/{clipId}/likes", {}).get(method, {}).get("responses", {})
            responses.pop("422", None)
        return schema

    app.openapi = openapi_without_unreachable_422  # type: ignore[method-assign]


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Refuse to serve without the required FFmpeg floor, then run the transcription worker (S-11)."""
    audio_validation.assert_supported_toolchain()
    service: TranscriptionService = app.state.transcription
    service.start()
    try:
        yield
    finally:
        service.stop()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    resolved_settings = settings if settings is not None else load_settings()

    app = FastAPI(
        title="Yappify API",
        version="2.0.0",
        description=(
            "Yappify short-form audio-sharing API. Endpoints requiring user context "
            "accept the `X-User-Id` header parameter directly in Swagger UI."
        ),
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=_lifespan,
    )
    app.state.settings = resolved_settings
    app.state.db_path = resolved_settings.db_path

    db.init_db(resolved_settings.db_path)
    seed.ensure_demo_content(resolved_settings.db_path)
    app.state.transcription = TranscriptionService(resolved_settings, build_engine(resolved_settings))
    register_exception_handlers(app)

    # system_router must precede users_router so /api/users/me matches before /api/users/{userId}.
    app.include_router(system_router)
    app.include_router(users_router)
    app.include_router(follows_router)
    app.include_router(clips_router)
    app.include_router(comments_router)
    app.include_router(likes_router)
    app.include_router(uploads_router)
    app.include_router(recordings_router)
    app.include_router(transcriptions_router)

    if resolved_settings.test_mode:
        _register_test_fault_middleware(app)
        app.include_router(test_system_router)
        if isinstance(app.state.transcription.engine, FakeEngine):
            app.include_router(test_transcriptions_router)

    _document_contract_exceptions(app)
    return app


app = create_app()
