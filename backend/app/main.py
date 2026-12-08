"""FastAPI application factory, exception handler wiring, and test-fault hook."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from app import db
from app.api.clips import router as clips_router
from app.api.recordings import router as recordings_router
from app.api.system import router as system_router
from app.api.system import test_router as test_system_router
from app.api.uploads import router as uploads_router
from app.config import Settings, load_settings
from app.errors import error_response, register_exception_handlers

TEST_FAULT_HEADER = "X-Test-Fault"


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
    """Align the generated schema with docs/backend-design.md §5 where FastAPI over-declares.

    E8's `clipId` is documented through `Path(description=...)`, which makes FastAPI add a
    generic 422 validation response. `parse_clip_id` is the only validator and it answers
    404 CLIP_NOT_FOUND, so the contract lists 404 and not 422. Remove the unreachable entry.
    """
    generated = app.openapi

    def openapi_without_unreachable_422() -> dict[str, object]:
        schema = generated()
        responses = (
            schema.get("paths", {})
            .get("/api/clips/{clipId}/audio", {})
            .get("get", {})
            .get("responses", {})
        )
        responses.pop("422", None)
        return schema

    app.openapi = openapi_without_unreachable_422  # type: ignore[method-assign]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    resolved_settings = settings if settings is not None else load_settings()

    app = FastAPI(
        title="Yappify API",
        version="1.0.0",
    )
    app.state.settings = resolved_settings
    app.state.db_path = resolved_settings.db_path

    db.init_db(resolved_settings.db_path)
    register_exception_handlers(app)
    app.include_router(system_router)
    app.include_router(uploads_router)
    app.include_router(recordings_router)
    app.include_router(clips_router)

    if resolved_settings.test_mode:
        _register_test_fault_middleware(app)
        app.include_router(test_system_router)

    _document_contract_exceptions(app)
    return app


app = create_app()
