"""Tests for user management (POST, GET, PATCH, DELETE, login), UUID identities, X-User-Id header auth, and following."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import MOCK_USER_ID  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_path = tmp_path / "users_follows.db"
    monkeypatch.setenv("YAPPIFY_DB_PATH", str(db_path))
    monkeypatch.delenv("YAPPIFY_TEST_MODE", raising=False)
    app = create_app()
    with TestClient(app) as tc:
        yield tc


def test_users_crud_uuid_identity_login_and_header_auth(client: TestClient) -> None:
    # /api/auth/* routes are removed
    assert client.post("/api/auth/register", json={"username": "alice"}).status_code == 404
    assert client.post("/api/auth/login", json={"username": "alice"}).status_code == 404

    # Create user via POST /api/users -> a server-generated UUIDv7
    reg = client.post(
        "/api/users",
        json={"username": "alice", "displayName": "Alice A"},
    )
    assert reg.status_code == 201
    alice = reg.json()
    alice_id = alice["id"]
    assert alice["username"] == "alice"
    assert alice["displayName"] == "Alice A"
    assert alice["createdAt"].endswith("Z")
    assert alice["lastLoginAt"] is None
    assert reg.headers["location"] == f"/api/users/{alice_id}"

    # Duplicate username -> 409 CONFLICT
    dup = client.post("/api/users", json={"username": "alice"})
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "CONFLICT"

    # Passwordless login via /api/users/login updates lastLoginAt
    login = client.post("/api/users/login", json={"username": "alice"})
    assert login.status_code == 200
    logged = login.json()
    assert logged["id"] == alice_id
    assert logged["lastLoginAt"] is not None

    # Login by userId also works; unknown or mismatched user -> 404
    assert client.post("/api/users/login", json={"userId": alice_id}).status_code == 200
    assert client.post("/api/users/login", json={"username": "nobody"}).status_code == 404
    assert (
        client.post(
            "/api/users/login",
            json={"username": "alice", "userId": MOCK_USER_ID},
        ).status_code
        == 404
    )

    # Create second user -> a distinct server-generated UUID
    bob_resp = client.post("/api/users", json={"username": "bob"})
    assert bob_resp.status_code == 201
    bob = bob_resp.json()
    bob_id = bob["id"]
    assert bob_id != alice_id
    assert bob["displayName"] == "bob"

    # GET /api/users paginated & GET /api/users/{userId}
    listed = client.get("/api/users", params={"page": 1, "pageSize": 2})
    assert listed.status_code == 200
    page1 = listed.json()
    assert page1["page"] == 1
    assert page1["pageSize"] == 2
    # demo_user (1) + the seeded service account + alice + bob
    assert page1["total"] == 4
    assert page1["totalPages"] == 2
    assert len(page1["items"]) == 2

    assert client.get(f"/api/users/{alice_id}").json()["username"] == "alice"
    assert client.get("/api/users/999").status_code == 404

    # Header auth checks on PATCH /api/users/{userId}
    assert client.patch(f"/api/users/{alice_id}", json={"displayName": "X"}).status_code == 401
    for bad_header in ("   ", "abc", "0", "-1", "999"):
        assert (
            client.patch(
                f"/api/users/{alice_id}",
                json={"displayName": "X"},
                headers={"X-User-Id": bad_header},
            ).status_code
            == 401
        )

    # Cross-user PATCH -> 403 FORBIDDEN
    assert (
        client.patch(
            f"/api/users/{alice_id}",
            json={"displayName": "Hacked"},
            headers={"X-User-Id": str(bob_id)},
        ).status_code
        == 403
    )
    # PATCH missing user -> 404
    assert (
        client.patch(
            "/api/users/999",
            json={"displayName": "X"},
            headers={"X-User-Id": str(bob_id)},
        ).status_code
        == 404
    )
    # PATCH own account username collision -> 409
    assert (
        client.patch(
            f"/api/users/{alice_id}",
            json={"username": "bob"},
            headers={"X-User-Id": str(alice_id)},
        ).status_code
        == 409
    )

    # Successful PATCH
    patched = client.patch(
        f"/api/users/{alice_id}",
        json={"username": "alice2", "displayName": "Alice Two"},
        headers={"X-User-Id": str(alice_id)},
    )
    assert patched.status_code == 200
    assert patched.json()["username"] == "alice2"
    assert patched.json()["displayName"] == "Alice Two"

    # GET /api/users/me respects X-User-Id if provided and validates invalid header
    me_alice = client.get("/api/users/me", headers={"X-User-Id": str(alice_id)})
    assert me_alice.status_code == 200
    assert me_alice.json() == {"id": alice_id, "displayName": "Alice Two"}
    assert client.get("/api/users/me", headers={"X-User-Id": "999"}).status_code == 401

    # DELETE /api/users/{userId}: cross-user -> 403, missing -> 404, own -> 204
    assert (
        client.delete(f"/api/users/{alice_id}", headers={"X-User-Id": str(bob_id)}).status_code
        == 403
    )
    assert (
        client.delete("/api/users/999", headers={"X-User-Id": str(bob_id)}).status_code == 404
    )
    assert (
        client.delete(f"/api/users/{alice_id}", headers={"X-User-Id": str(alice_id)}).status_code
        == 204
    )
    assert client.get(f"/api/users/{alice_id}").status_code == 404


def test_user_validation_errors(client: TestClient) -> None:
    assert client.post("/api/users", json={"username": "   "}).status_code == 422
    assert (
        client.post("/api/users", json={"username": "u", "displayName": "  "}).status_code
        == 422
    )
    assert client.post("/api/users/login", json={}).status_code == 422
    assert client.post("/api/users/login", json={"username": "  "}).status_code == 422
    assert client.post("/api/users/login", json={"userId": 0}).status_code == 422
    assert (
        client.patch(f"/api/users/{MOCK_USER_ID}", json={}, headers={"X-User-Id": MOCK_USER_ID}).status_code
        == 422
    )
    assert (
        client.patch(
            f"/api/users/{MOCK_USER_ID}",
            json={"username": "  "},
            headers={"X-User-Id": MOCK_USER_ID},
        ).status_code
        == 422
    )


def test_follow_unfollow_and_pagination(client: TestClient) -> None:
    u1 = client.post("/api/users", json={"username": "alice"}).json()["id"]
    u2 = client.post("/api/users", json={"username": "bob"}).json()["id"]
    u3 = client.post("/api/users", json={"username": "cara"}).json()["id"]

    # Auth required
    assert client.post(f"/api/users/{u2}/follow").status_code == 401
    assert client.delete(f"/api/users/{u2}/follow").status_code == 401

    # Self-follow rejected
    self_f = client.post(f"/api/users/{u1}/follow", headers={"X-User-Id": str(u1)})
    assert self_f.status_code == 422

    # Unknown target user -> 404
    assert client.post("/api/users/999/follow", headers={"X-User-Id": str(u1)}).status_code == 404
    assert client.delete("/api/users/999/follow", headers={"X-User-Id": str(u1)}).status_code == 404
    assert client.get("/api/users/999/followers").status_code == 404
    assert client.get("/api/users/999/following").status_code == 404

    # Follow u2 and u3 from u1, and u2 from u3
    f1 = client.post(f"/api/users/{u2}/follow", headers={"X-User-Id": str(u1)})
    assert f1.status_code == 201
    assert f1.json()["id"] == 1
    assert f1.json()["followerId"] == u1
    assert f1.json()["followedId"] == u2
    assert f1.json()["createdAt"].endswith("Z")

    # Duplicate follow -> 409
    assert client.post(f"/api/users/{u2}/follow", headers={"X-User-Id": str(u1)}).status_code == 409

    assert client.post(f"/api/users/{u3}/follow", headers={"X-User-Id": str(u1)}).status_code == 201
    assert client.post(f"/api/users/{u2}/follow", headers={"X-User-Id": str(u3)}).status_code == 201

    # Paginated followers of u2
    followers_p1 = client.get(f"/api/users/{u2}/followers", params={"page": 1, "pageSize": 1})
    assert followers_p1.status_code == 200
    assert followers_p1.json()["total"] == 2
    assert followers_p1.json()["totalPages"] == 2
    assert len(followers_p1.json()["items"]) == 1

    # Paginated following of u1
    following_p1 = client.get(f"/api/users/{u1}/following", params={"page": 1, "pageSize": 10})
    assert following_p1.status_code == 200
    assert following_p1.json()["total"] == 2
    assert {item["followedId"] for item in following_p1.json()["items"]} == {u2, u3}

    # Unfollow u2 -> 204, then second unfollow -> 404 FOLLOW_NOT_FOUND
    assert client.delete(f"/api/users/{u2}/follow", headers={"X-User-Id": str(u1)}).status_code == 204
    assert client.delete(f"/api/users/{u2}/follow", headers={"X-User-Id": str(u1)}).status_code == 404
    assert client.get(f"/api/users/{u2}/followers").json()["total"] == 1
