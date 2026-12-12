"""Contract test: the served OpenAPI document matches docs/backend-design.md §5.

Also pins the committed copy `docs/openapi.json` to the code, so the schema cannot drift
without a failing test.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import (  # noqa: E402
    DEFAULT_PROBE_TIMEOUT_SECONDS,
    DEFAULT_RECORDING_DECODE_TIMEOUT_SECONDS,
    DEFAULT_UPLOAD_DECODE_TIMEOUT_SECONDS,
    Settings,
)
from app.main import create_app  # noqa: E402

DOCS_OPENAPI = REPO_ROOT / "docs" / "openapi.json"

# method -> required documented status codes, from docs/backend-design.md §5.
EXPECTED_RESPONSES: dict[tuple[str, str], set[str]] = {
    ("get", "/api/health"): {"200", "500", "503"},
    ("get", "/api/users/me"): {"200", "500"},
    ("post", "/api/uploads"): {"201", "400", "413", "415", "422", "500", "503"},
    ("get", "/api/uploads/current"): {"200", "404", "500"},
    ("delete", "/api/uploads/current"): {"204", "500"},
    ("post", "/api/recordings"): {"201", "400", "413", "415", "422", "500", "503"},
    ("get", "/api/recordings/current"): {"200", "404", "500"},
    ("get", "/api/clips/{clipId}/audio"): {"200", "206", "404", "500"},
    # Idempotent like sub-resource (docs/backend-design.md §11, amended 2026-12-11).
    ("put", "/api/clips/{clipId}/likes"): {"200", "201", "401", "404", "500"},
    ("delete", "/api/clips/{clipId}/likes"): {"200", "401", "404", "500"},
    # S-11 (docs/design/S-11-api-contract-proposal.md §5)
    ("get", "/api/clips/{clipId}/transcription"): {"200", "401", "404", "500"},
    ("post", "/api/clips/{clipId}/transcription"): {"202", "401", "403", "404", "409", "500", "503"},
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


def test_served_schema_has_every_contract_operation(schema: dict[str, object]) -> None:
    paths = schema["paths"]  # type: ignore[index]
    for method, path in EXPECTED_RESPONSES:
        assert path in paths, f"{path} missing from OpenAPI"
        assert method in paths[path], f"{method.upper()} {path} missing from OpenAPI"

    # E8 must not advertise the unreachable generic 422 (design §5, clipId note).
    assert "422" not in paths["/api/clips/{clipId}/audio"]["get"]["responses"]

    # POST on the like sub-resource is removed; PUT/DELETE are the only mutations.
    assert "post" not in paths["/api/clips/{clipId}/likes"], (
        "POST /api/clips/{clipId}/likes was removed in the idempotent like amendment"
    )


def test_like_operations_have_exactly_their_contracted_statuses(schema: dict[str, object]) -> None:
    """The like sub-resource must not re-advertise 409 or the unreachable 422 (§11)."""
    for method in ("put", "delete"):
        documented = set(
            schema["paths"]["/api/clips/{clipId}/likes"][method]["responses"]  # type: ignore[index]
        )
        assert documented == EXPECTED_RESPONSES[(method, "/api/clips/{clipId}/likes")], (
            f"{method.upper()} /api/clips/{{clipId}}/likes: {documented}"
        )


@pytest.mark.parametrize(("method", "path", "statuses"), [
    (m, p, s) for (m, p), s in EXPECTED_RESPONSES.items()
])
def test_contract_error_statuses_are_documented(
    schema: dict[str, object], method: str, path: str, statuses: set[str]
) -> None:
    documented = set(schema["paths"][path][method]["responses"])  # type: ignore[index]
    assert statuses <= documented, f"{method.upper()} {path}: missing {statuses - documented}"


def test_binary_request_and_response_bodies_are_documented(schema: dict[str, object]) -> None:
    uploads = schema["paths"]["/api/uploads"]["post"]["requestBody"]["content"]  # type: ignore[index]
    for content_type in ("audio/mpeg", "audio/wav", "audio/mp4", "application/octet-stream"):
        assert uploads[content_type]["schema"] == {"type": "string", "format": "binary"}

    recordings = schema["paths"]["/api/recordings"]["post"]["requestBody"]["content"]  # type: ignore[index]
    for content_type in ("audio/*", "application/octet-stream"):
        assert recordings[content_type]["schema"] == {"type": "string", "format": "binary"}

    audio_200 = schema["paths"]["/api/clips/{clipId}/audio"]["get"]["responses"]["200"]  # type: ignore[index]
    assert audio_200["content"]["audio/*"]["schema"] == {"type": "string", "format": "binary"}


def test_committed_openapi_json_matches_the_app(schema: dict[str, object]) -> None:
    assert DOCS_OPENAPI.is_file(), "docs/openapi.json is missing; export it from app.openapi()"
    expected = json.dumps(schema, sort_keys=True, indent=2) + "\n"
    assert DOCS_OPENAPI.read_text() == expected, (
        "docs/openapi.json is stale; regenerate with sort_keys=True, indent=2"
    )


def test_reset_route_is_hidden_even_in_test_mode(tmp_path: Path) -> None:
    app = create_app(_settings(tmp_path, test_mode=True))
    assert "test/reset" not in json.dumps(app.openapi())

    with TestClient(app) as client:
        assert client.post("/api/test/reset").status_code == 204
        docs = client.get("/docs")
        served = client.get("/openapi.json")
        assert docs.status_code == 200
        assert served.status_code == 200
        assert "test/reset" not in json.dumps(served.json())
