"""Unit tests for backend config parsing, uniform error handlers, and main test-mode wiring."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import config  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.main import TEST_FAULT_HEADER, create_app  # noqa: E402


def test_config_default_db_path_and_positive_float_parsing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """config resolves default DB path and falls back on invalid/non-positive/non-finite floats."""
    monkeypatch.delenv("YAPPIFY_DB_PATH", raising=False)
    assert config.get_db_path() == config.DEFAULT_DB_PATH

    custom_db = tmp_path / "sub" / "custom.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", f"  {custom_db}  ")
    assert config.get_db_path() == custom_db.resolve()

    monkeypatch.delenv("YAPPIFY_PROBE_TIMEOUT_SECONDS", raising=False)
    assert config.get_probe_timeout_seconds() == config.DEFAULT_PROBE_TIMEOUT_SECONDS

    for bad_val in ("not-a-float", "0", "-2.5", "nan", "inf", "-inf"):
        monkeypatch.setenv("YAPPIFY_PROBE_TIMEOUT_SECONDS", bad_val)
        assert config.get_probe_timeout_seconds() == config.DEFAULT_PROBE_TIMEOUT_SECONDS

    monkeypatch.setenv("YAPPIFY_PROBE_TIMEOUT_SECONDS", "3.25")
    assert config.get_probe_timeout_seconds() == pytest.approx(3.25)


def test_error_handlers_render_uniform_envelope_without_leaking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RequestValidationError, HTTPException, sqlite3.Error, and Exception all match ErrorResponse."""
    db_path = tmp_path / "errors.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)

    app = create_app()

    @app.get("/_test/validate")
    def _validate(count: int) -> dict[str, int]:
        return {"count": count}

    @app.get("/_test/http/{status_code}")
    def _http(status_code: int) -> None:
        raise HTTPException(
            status_code=status_code,
            detail="sensitive internal detail",
            headers={"X-Custom-Error": "yes"},
        )

    @app.get("/_test/sqlite-error")
    def _sqlite_err() -> None:
        raise sqlite3.OperationalError("simulated sqlite failure")

    @app.get("/_test/unhandled-error")
    def _unhandled_err() -> None:
        raise RuntimeError("simulated unexpected failure")

    @app.get("/_test/api-error-custom")
    def _api_err() -> None:
        raise ApiError("UPLOAD_FAILED", 400, message="Custom message", details={"k": "v"})

    with TestClient(app, raise_server_exceptions=False) as client:
        # RequestValidationError -> 422 VALIDATION_ERROR with details.fields
        r_val = client.get("/_test/validate", params={"count": "not-an-int"})
        assert r_val.status_code == 422
        body_val = r_val.json()
        assert body_val["error"]["code"] == "VALIDATION_ERROR"
        assert isinstance(body_val["error"]["details"]["fields"], list)
        assert body_val["error"]["details"]["fields"][0]["loc"] == ["query", "count"]

        # Mapped StarletteHTTPException preserves headers and omits raw detail
        r_415 = client.get("/_test/http/415")
        assert r_415.status_code == 415
        assert r_415.headers["X-Custom-Error"] == "yes"
        assert r_415.json() == {
            "error": {
                "code": "UNSUPPORTED_FORMAT",
                "message": "Unsupported audio format. Please select MP3, WAV, or M4A.",
                "details": None,
            }
        }

        # Unmapped 4xx -> VALIDATION_ERROR; unmapped 5xx -> INTERNAL_ERROR
        r_418 = client.get("/_test/http/418")
        assert r_418.status_code == 418
        assert r_418.json()["error"]["code"] == "VALIDATION_ERROR"

        r_502 = client.get("/_test/http/502")
        assert r_502.status_code == 502
        assert r_502.json()["error"]["code"] == "INTERNAL_ERROR"

        # sqlite3.Error -> 500 STORAGE_FAILED
        r_sql = client.get("/_test/sqlite-error")
        assert r_sql.status_code == 500
        assert r_sql.json()["error"]["code"] == "STORAGE_FAILED"

        # Unhandled Exception -> 500 INTERNAL_ERROR
        r_exc = client.get("/_test/unhandled-error")
        assert r_exc.status_code == 500
        assert r_exc.json()["error"]["code"] == "INTERNAL_ERROR"

        # ApiError with custom message and details
        r_api = client.get("/_test/api-error-custom")
        assert r_api.status_code == 400
        assert r_api.json() == {
            "error": {"code": "UPLOAD_FAILED", "message": "Custom message", "details": {"k": "v"}}
        }


def test_test_fault_middleware_and_reset_route_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """X-Test-Fault and POST /api/test/reset activate only when YAPPIFY_TEST_MODE=1."""
    db_path = tmp_path / "faults.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))

    # Disabled by default
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app_prod = create_app()
    with TestClient(app_prod) as client:
        r_health = client.get("/api/health", headers={TEST_FAULT_HEADER: "storage_failed"})
        assert r_health.status_code == 200
        r_reset = client.post("/api/test/reset")
        assert r_reset.status_code == 404
        assert r_reset.json()["error"]["code"] == "CLIP_NOT_FOUND"

    # Enabled with YAPPIFY_TEST_MODE=1
    monkeypatch.setenv("YAPPIFY_TEST_MODE", "1")
    app_test = create_app()
    with TestClient(app_test) as client:
        assert "/api/test/reset" not in app_test.openapi()["paths"]

        r_ok = client.get("/api/health")
        assert r_ok.status_code == 200

        r_sf = client.get("/api/health", headers={TEST_FAULT_HEADER: "storage_failed"})
        assert r_sf.status_code == 500
        assert r_sf.json()["error"]["code"] == "STORAGE_FAILED"

        r_ie = client.get("/api/health", headers={TEST_FAULT_HEADER: "internal_error"})
        assert r_ie.status_code == 500
        assert r_ie.json()["error"]["code"] == "INTERNAL_ERROR"

        r_reset = client.post("/api/test/reset")
        assert r_reset.status_code == 204
        assert r_reset.content == b""
