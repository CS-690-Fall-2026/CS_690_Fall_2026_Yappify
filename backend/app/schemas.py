"""Pydantic v2 request, response, and error schemas (docs/backend-design.md §7)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Base schema serializing fields as camelCase and forbidding extra fields."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


ErrorCode = Literal[
    "VALIDATION_ERROR",
    "OWNERSHIP_NOT_CONFIRMED",
    "UNSUPPORTED_FORMAT",
    "FILE_TOO_LARGE",
    "UPLOAD_FAILED",
    "INVALID_AUDIO",
    "DURATION_LIMIT",
    "CLIP_NOT_FOUND",
    "STORAGE_FAILED",
    "DECODER_UNAVAILABLE",
    "INTERNAL_ERROR",
]


class ErrorBody(BaseModel):
    """Structured error payload inside ErrorResponse."""

    code: ErrorCode
    message: str = Field(min_length=1)
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    """Uniform error response envelope returned by every endpoint."""

    error: ErrorBody


class HealthResponse(BaseModel):
    """Health check response body for E1 GET /api/health."""

    status: Literal["ok"]


class CurrentUserResponse(CamelModel):
    """Mock current user response body for E2 GET /api/users/me."""

    id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)


class UploadQuery(CamelModel):
    """Query parameter schema for E3 POST /api/uploads."""

    file_name: str = Field(min_length=1, max_length=255)
    ownership_confirmed: bool


class ClipBase(CamelModel):
    """Fields shared by persisted upload and recording clip responses."""

    id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    owner_id: str = Field(min_length=1)
    status: Literal["unpublished"]
    audio_url: str
    created_at: datetime


class UploadClipResponse(ClipBase):
    """Response body for E3 POST /api/uploads and E4 GET /api/uploads/current."""

    source: Literal["upload"]
    mime_type: Literal["audio/mpeg", "audio/wav", "audio/mp4"]
    file_name: str = Field(min_length=1)
    duration_seconds: float = Field(gt=0, le=60, allow_inf_nan=False)
    byte_size: int = Field(gt=0, le=20_971_520)


class RecordingClipResponse(ClipBase):
    """Response body for E6 POST /api/recordings and E7 GET /api/recordings/current."""

    source: Literal["recording"]
    mime_type: Literal[
        "audio/webm",
        "audio/ogg",
        "audio/mp4",
        "audio/wav",
        "audio/mpeg",
    ]
    duration_seconds: float = Field(ge=0, allow_inf_nan=False)
    byte_size: int = Field(gt=0, le=52_428_800)
