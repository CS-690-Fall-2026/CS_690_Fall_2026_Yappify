"""Pydantic v2 request, response, and error schemas."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel

T = TypeVar("T")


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
    "UNAUTHORIZED",
    "FORBIDDEN",
    "USER_NOT_FOUND",
    "FOLLOW_NOT_FOUND",
    "COMMENT_NOT_FOUND",
    "LIKE_NOT_FOUND",
    "CONFLICT",
    "STORAGE_FAILED",
    "DECODER_UNAVAILABLE",
    "INTERNAL_ERROR",
    "TRANSCRIPTION_NOT_RETRYABLE",
    "TRANSCRIPTION_DISABLED",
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


USER_ID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"


class CurrentUserResponse(CamelModel):
    """Mock current user response body for E2 GET /api/users/me."""

    id: str = Field(pattern=USER_ID_PATTERN)
    display_name: str = Field(min_length=1)


class UploadQuery(CamelModel):
    """Query parameter schema for E3 POST /api/uploads."""

    file_name: str = Field(min_length=1, max_length=255)
    ownership_confirmed: bool


class ClipBase(CamelModel):
    """Fields shared by persisted upload and recording clip responses."""

    id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    owner_id: str = Field(pattern=USER_ID_PATTERN)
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


def _strip_required(value: str, field_label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_label} must not be blank")
    return stripped


class UserCreateRequest(CamelModel):
    """Request body for registering or creating a user."""

    username: str = Field(min_length=1, max_length=64)
    display_name: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("username")
    @classmethod
    def _validate_username(cls, value: str) -> str:
        return _strip_required(value, "username")

    @field_validator("display_name")
    @classmethod
    def _validate_display_name(cls, value: str | None) -> str | None:
        return _strip_required(value, "displayName") if value is not None else None


class UserLoginRequest(CamelModel):
    """Request body for passwordless user login."""

    username: str | None = Field(default=None, min_length=1, max_length=64)
    user_id: str | None = Field(default=None, pattern=USER_ID_PATTERN)

    @field_validator("username")
    @classmethod
    def _validate_username(cls, value: str | None) -> str | None:
        return _strip_required(value, "username") if value is not None else None

    @model_validator(mode="after")
    def _require_identifier(self) -> UserLoginRequest:
        if self.username is None and self.user_id is None:
            raise ValueError("Either username or userId must be provided")
        return self


class UserUpdateRequest(CamelModel):
    """Request body for partial user updates (PATCH)."""

    username: str | None = Field(default=None, min_length=1, max_length=64)
    display_name: str | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("username")
    @classmethod
    def _validate_username(cls, value: str | None) -> str | None:
        return _strip_required(value, "username") if value is not None else None

    @field_validator("display_name")
    @classmethod
    def _validate_display_name(cls, value: str | None) -> str | None:
        return _strip_required(value, "displayName") if value is not None else None

    @model_validator(mode="after")
    def _require_any_field(self) -> UserUpdateRequest:
        if self.username is None and self.display_name is None:
            raise ValueError("At least one of username or displayName must be provided")
        return self


class UserResponse(CamelModel):
    """User representation returned by user management endpoints."""

    id: str = Field(pattern=USER_ID_PATTERN)
    username: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    created_at: datetime
    last_login_at: datetime | None = None


class FollowResponse(CamelModel):
    """Follow relationship record."""

    id: int = Field(ge=1)
    follower_id: str = Field(pattern=USER_ID_PATTERN)
    followed_id: str = Field(pattern=USER_ID_PATTERN)
    created_at: datetime


class ClipResponse(CamelModel):
    """Metadata response for uploaded audio clips."""

    id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    owner_id: str = Field(pattern=USER_ID_PATTERN)
    title: str = Field(min_length=1)
    description: str | None = None
    transcript: str | None = None
    mime_type: Literal["audio/mpeg", "audio/wav", "audio/mp4"]
    file_name: str = Field(min_length=1)
    duration_seconds: float = Field(gt=0, le=60, allow_inf_nan=False)
    byte_size: int = Field(gt=0, le=20_971_520)
    audio_url: str
    created_at: datetime
    # Interaction summary so a card can render without a request per clip. `liked_by_me` is
    # always false when the request carries no `X-User-Id`.
    like_count: int = Field(ge=0)
    comment_count: int = Field(ge=0)
    liked_by_me: bool


class CommentCreateRequest(CamelModel):
    """Request body for posting a comment on a clip."""

    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def _validate_text(cls, value: str) -> str:
        return _strip_required(value, "text")


class CommentResponse(CamelModel):
    """Comment representation."""

    id: int = Field(ge=1)
    user_id: str = Field(pattern=USER_ID_PATTERN)
    clip_id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    text: str = Field(min_length=1)
    created_at: datetime


class LikeResponse(CamelModel):
    """Like representation."""

    id: int = Field(ge=1)
    user_id: str = Field(pattern=USER_ID_PATTERN)
    clip_id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    created_at: datetime


class LikeStateResponse(CamelModel):
    """Committed like state after an idempotent PUT or DELETE on the like sub-resource."""

    liked_by_me: bool
    like_count: int = Field(ge=0)


class LikeImportRequest(CamelModel):
    """Request body for importing client-held likes after sign-in."""

    clip_ids: list[str] = Field(
        min_length=1,
        max_length=200,
        description="Clip identifiers (clip-<positive_int>) whose likes client held while logged out.",
    )

    @field_validator("clip_ids")
    @classmethod
    def _validate_clip_ids(cls, value: list[str]) -> list[str]:
        pattern = re.compile(r"^clip-[1-9][0-9]*$")
        for clip_id in value:
            if not pattern.fullmatch(clip_id):
                raise ValueError(f"Invalid clip id {clip_id!r}; expected clip-<positive_int>.")
        return value


class LikeImportResponse(CamelModel):
    """Result of importing client-held likes."""

    imported: int = Field(ge=0)
    skipped: int = Field(ge=0)
    likes: list[LikeResponse]


class PaginatedResponse(CamelModel, Generic[T]):
    """Generic paginated list response."""

    items: list[T]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)


# ---------------------------------------------------------------------------
# S-11 automatic transcription (docs/design/S-11-api-contract-proposal.md §3)
# ---------------------------------------------------------------------------

TranscriptionStatus = Literal["pending", "processing", "completed", "failed", "disabled"]

TranscriptionErrorCode = Literal[
    "ENGINE_UNAVAILABLE",
    "AUDIO_INTEGRITY",
    "AUDIO_TOO_LONG",
    "AUDIO_DECODE_FAILED",
    "TIMEOUT",
    "INFERENCE_FAILED",
    "INTERRUPTED",
]


class TranscriptionFailure(CamelModel):
    """Why an automatic transcription failed; the message is shown to users."""

    code: TranscriptionErrorCode
    message: str = Field(min_length=1)


class TranscriptionResponse(CamelModel):
    """Automatic transcription state for one clip (separate from the creator-entered transcript)."""

    clip_id: str = Field(pattern=r"^clip-[1-9][0-9]*$")
    status: TranscriptionStatus
    text: str | None
    no_speech: bool
    language: str | None
    language_probability: float | None = Field(default=None, ge=0, le=1)
    model: str | None
    error: TranscriptionFailure | None
    attempts: int = Field(ge=0)
    updated_at: datetime | None
    completed_at: datetime | None


class FakeTranscriptionOutcome(CamelModel):
    """Test-mode only: one scripted fake-engine outcome."""

    text: str | None = None
    no_speech: bool = False
    language: str | None = None
    language_probability: float | None = Field(default=None, ge=0, le=1)
    fail_with: TranscriptionErrorCode | None = None
    delay_seconds: float = Field(default=0.0, ge=0, le=600)


class FakeTranscriptionScript(CamelModel):
    """Test-mode only: body of POST /api/test/transcription-script."""

    outcomes: list[FakeTranscriptionOutcome]
