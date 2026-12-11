"""Uniform error envelope, API exception type, and FastAPI exception handlers."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas import ErrorBody, ErrorCode, ErrorResponse

logger = logging.getLogger(__name__)

# Exact user-facing messages matching frontend/src/audio/upload.ts and docs/backend-design.md §5
ERROR_MESSAGES: dict[ErrorCode, str] = {
    "VALIDATION_ERROR": "The audio file could not be loaded. Please try again.",
    "OWNERSHIP_NOT_CONFIRMED": "Please confirm that you own this audio or have permission to upload it.",
    "UNSUPPORTED_FORMAT": "Unsupported audio format. Please select MP3, WAV, or M4A.",
    "FILE_TOO_LARGE": "Audio files must be 20 MB or smaller.",
    "UPLOAD_FAILED": "The audio file could not be loaded. Please try again.",
    "INVALID_AUDIO": "This audio file could not be played or is invalid.",
    "DURATION_LIMIT": "Audio clips must be 60 seconds or shorter.",
    "CLIP_NOT_FOUND": "The audio file could not be loaded. Please try again.",
    "UNAUTHORIZED": "Missing or invalid X-User-Id header.",
    "FORBIDDEN": "You do not have permission to perform this action.",
    "USER_NOT_FOUND": "User not found.",
    "FOLLOW_NOT_FOUND": "Follow relationship not found.",
    "COMMENT_NOT_FOUND": "Comment not found.",
    "LIKE_NOT_FOUND": "Like not found.",
    "CONFLICT": "The requested resource conflicts with existing state.",
    "STORAGE_FAILED": "The audio file could not be loaded. Please try again.",
    "DECODER_UNAVAILABLE": "The audio file could not be loaded. Please try again.",
    "INTERNAL_ERROR": "The audio file could not be loaded. Please try again.",
    "TRANSCRIPTION_NOT_RETRYABLE": "This transcription cannot be retried in its current state.",
    "TRANSCRIPTION_DISABLED": "Automatic transcription is turned off on this server.",
}

_HTTP_STATUS_TO_CODE: dict[int, ErrorCode] = {
    400: "UPLOAD_FAILED",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "CLIP_NOT_FOUND",
    409: "CONFLICT",
    413: "FILE_TOO_LARGE",
    415: "UNSUPPORTED_FORMAT",
    422: "VALIDATION_ERROR",
    503: "DECODER_UNAVAILABLE",
}


class ApiError(Exception):
    """Domain/HTTP error rendered as the standard ErrorResponse envelope."""

    def __init__(
        self,
        code: ErrorCode,
        status_code: int,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code: ErrorCode = code
        self.status_code = status_code
        self.message = message if message is not None else ERROR_MESSAGES[code]
        self.details = details
        super().__init__(self.message)


def error_response(
    code: ErrorCode,
    status_code: int,
    *,
    message: str | None = None,
    details: dict[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Build a JSONResponse conforming to `{error: {code, message, details}}`."""
    resolved_message = message if message is not None else ERROR_MESSAGES[code]
    payload = ErrorResponse(
        error=ErrorBody(code=code, message=resolved_message, details=details)
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(),
        headers=dict(headers) if headers else None,
    )


def _format_validation_fields(exc: RequestValidationError) -> list[dict[str, Any]]:
    """Extract JSON-serializable field error summaries from RequestValidationError."""
    fields: list[dict[str, Any]] = []
    for err in exc.errors():
        fields.append(
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "")),
                "type": str(err.get("type", "")),
            }
        )
    return fields


async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    """Render an ApiError using the contract error envelope."""
    return error_response(
        exc.code,
        exc.status_code,
        message=exc.message,
        details=exc.details,
    )


async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Convert FastAPI RequestValidationError into 422 VALIDATION_ERROR."""
    return error_response(
        "VALIDATION_ERROR",
        422,
        details={"fields": _format_validation_fields(exc)},
    )


async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Convert Starlette/FastAPI HTTPException into the standard error envelope."""
    status = exc.status_code
    if status in _HTTP_STATUS_TO_CODE:
        code = _HTTP_STATUS_TO_CODE[status]
    elif status >= 500:
        code = "INTERNAL_ERROR"
    else:
        code = "VALIDATION_ERROR"
    return error_response(code, status, headers=exc.headers)


async def sqlite_error_handler(_request: Request, exc: sqlite3.Error) -> JSONResponse:
    """Map SQLite errors to 500 STORAGE_FAILED."""
    logger.exception("SQLite storage failure: %s", exc)
    return error_response("STORAGE_FAILED", 500)


async def unhandled_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    """Map any unexpected exception to 500 INTERNAL_ERROR."""
    logger.exception("Unhandled backend exception: %s", exc)
    return error_response("INTERNAL_ERROR", 500)


def register_exception_handlers(app: FastAPI) -> None:
    """Register all uniform error handlers on the given FastAPI application."""
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(sqlite3.Error, sqlite_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
