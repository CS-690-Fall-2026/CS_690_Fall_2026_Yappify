"""Contract test: the served OpenAPI document and Swagger UI match the backend routes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import (  # noqa: E402
    DEFAULT_PROBE_TIMEOUT_SECONDS,
    DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS,
    DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS,
    Settings,
)
from app.main import create_app  # noqa: E402

# (method, path) -> required documented status codes.
EXPECTED_RESPONSES: dict[tuple[str, str], set[str]] = {
    ("get", "/api/health"): {"200", "500", "503"},
    ("get", "/api/users/me"): {"200", "401", "500"},
    ("post", "/api/users"): {"201", "409", "422", "500"},
    ("post", "/api/users/login"): {"200", "404", "422", "500"},
    ("get", "/api/users"): {"200", "422", "500"},
    ("get", "/api/users/{userId}"): {"200", "404", "422", "500"},
    ("patch", "/api/users/{userId}"): {"200", "401", "403", "404", "409", "422", "500"},
    ("delete", "/api/users/{userId}"): {"204", "401", "403", "404", "422", "500"},
    ("post", "/api/users/{userId}/follow"): {"201", "401", "404", "409", "422", "500"},
    ("delete", "/api/users/{userId}/follow"): {"204", "401", "404", "422", "500"},
    ("get", "/api/users/{userId}/followers"): {"200", "404", "422", "500"},
    ("get", "/api/users/{userId}/following"): {"200", "404", "422", "500"},
    ("post", "/api/clips"): {"201", "400", "401", "413", "415", "422", "500", "503"},
    ("get", "/api/clips"): {"200", "422", "500"},
    ("get", "/api/users/{userId}/clips"): {"200", "404", "422", "500"},
    ("get", "/api/clips/{clipId}"): {"200", "404", "500"},
    ("delete", "/api/clips/{clipId}"): {"204", "401", "403", "404", "500"},
    ("get", "/api/clips/{clipId}/audio"): {"200", "401", "404", "500"},
    ("post", "/api/clips/{clipId}/comments"): {"201", "401", "404", "422", "500"},
    ("get", "/api/clips/{clipId}/comments"): {"200", "404", "422", "500"},
    ("get", "/api/users/{userId}/comments"): {"200", "404", "422", "500"},
    ("delete", "/api/comments/{commentId}"): {"204", "401", "403", "404", "422", "500"},
    ("post", "/api/clips/{clipId}/likes"): {"201", "401", "404", "409", "500"},
    ("get", "/api/clips/{clipId}/likes"): {"200", "404", "422", "500"},
    ("get", "/api/users/{userId}/likes"): {"200", "404", "422", "500"},
    ("delete", "/api/likes/{likeId}"): {"204", "401", "403", "404", "422", "500"},
    ("delete", "/api/clips/{clipId}/likes"): {"204", "401", "404", "500"},
    ("post", "/api/uploads"): {"201", "400", "413", "415", "422", "500", "503"},
    ("get", "/api/uploads/current"): {"200", "401", "404", "500"},
    ("delete", "/api/uploads/current"): {"204", "401", "500"},
    ("post", "/api/recordings"): {"201", "400", "413", "415", "422", "500", "503"},
    ("get", "/api/recordings/current"): {"200", "401", "404", "500"},
}


def _settings(tmp_path: Path, *, test_mode: bool) -> Settings:
    return Settings(
        db_path=tmp_path / "yappify.db",
        test_mode=test_mode,
        probe_timeout_seconds=DEFAULT_PROBE_TIMEOUT_SECONDS,
        upload_decode_timeout_seconds=DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS,
        recording_decode_timeout_seconds=DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS,
    )


@pytest.fixture()
def schema(tmp_path: Path) -> dict[str, object]:
    return create_app(_settings(tmp_path, test_mode=False)).openapi()


def test_served_schema_has_every_contract_operation_and_no_auth_routes(
    schema: dict[str, object],
) -> None:
    paths = schema["paths"]  # type: ignore[index]
    assert "/api/auth/register" not in paths
    assert "/api/auth/login" not in paths
    for method, path in EXPECTED_RESPONSES:
        assert path in paths, f"{path} missing from OpenAPI"
        assert method in paths[path], f"{method.upper()} {path} missing from OpenAPI"

    assert "422" not in paths["/api/clips/{clipId}/audio"]["get"]["responses"]
    assert "422" not in paths["/api/clips/{clipId}"]["get"]["responses"]


@pytest.mark.parametrize(
    ("method", "path", "statuses"),
    [(m, p, s) for (m, p), s in EXPECTED_RESPONSES.items()],
)
def test_contract_error_statuses_are_documented(
    schema: dict[str, object], method: str, path: str, statuses: set[str]
) -> None:
    documented = set(schema["paths"][path][method]["responses"])  # type: ignore[index]
    assert statuses <= documented, f"{method.upper()} {path}: missing {statuses - documented}"


def test_binary_multipart_and_swagger_header_parameter_documented(
    schema: dict[str, object],
) -> None:
    uploads = schema["paths"]["/api/uploads"]["post"]["requestBody"]["content"]  # type: ignore[index]
    for content_type in ("audio/mpeg", "audio/wav", "audio/mp4", "application/octet-stream"):
        assert uploads[content_type]["schema"] == {"type": "string", "format": "binary"}

    recordings = schema["paths"]["/api/recordings"]["post"]["requestBody"]["content"]  # type: ignore[index]
    for content_type in ("audio/*", "application/octet-stream"):
        assert recordings[content_type]["schema"] == {"type": "string", "format": "binary"}

    clips_upload = schema["paths"]["/api/clips"]["post"]["requestBody"]["content"]  # type: ignore[index]
    assert "multipart/form-data" in clips_upload

    audio_200 = schema["paths"]["/api/clips/{clipId}/audio"]["get"]["responses"]["200"]  # type: ignore[index]
    assert audio_200["content"]["audio/*"]["schema"] == {"type": "string", "format": "binary"}

    # X-User-Id appears directly as a header parameter on endpoints needing user context
    for method, path in (
        ("patch", "/api/users/{userId}"),
        ("delete", "/api/users/{userId}"),
        ("post", "/api/users/{userId}/follow"),
        ("post", "/api/clips"),
        ("delete", "/api/clips/{clipId}"),
        ("post", "/api/clips/{clipId}/comments"),
        ("post", "/api/clips/{clipId}/likes"),
    ):
        params = schema["paths"][path][method]["parameters"]  # type: ignore[index]
        assert any(
            p.get("name") == "X-User-Id" and p.get("in") == "header" for p in params
        ), f"X-User-Id header missing from {method.upper()} {path}"


def test_swagger_docs_and_reset_route_hidden_in_test_mode(tmp_path: Path) -> None:
    app = create_app(_settings(tmp_path, test_mode=True))
    assert "test/reset" not in json.dumps(app.openapi())

    with TestClient(app) as client:
        assert client.post("/api/test/reset").status_code == 204
        docs = client.get("/docs")
        redoc = client.get("/redoc")
        served = client.get("/openapi.json")
        assert docs.status_code == 200
        assert "Swagger UI" in docs.text
        assert redoc.status_code == 200
        assert served.status_code == 200
        assert "test/reset" not in json.dumps(served.json())
