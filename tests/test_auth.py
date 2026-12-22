"""Authentication flow tests: register, login, refresh, logout, password reset."""

import pytest


def test_register_returns_token_pair(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"username": "bob", "email": "bob@example.com", "password": "password123"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


def test_register_duplicate_email_conflicts(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"username": "bob2", "email": "bob@example.com", "password": "password123"},
    )
    assert r.status_code == 409


def test_register_duplicate_username_conflicts(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"username": "bob", "email": "bob3@example.com", "password": "password123"},
    )
    assert r.status_code == 409


def test_register_validation_error(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"username": "x", "email": "not-an-email", "password": "short"},
    )
    assert r.status_code == 422


def test_login_success_and_failure(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "password123"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["access_token"]

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "wrong-password"},
    )
    assert r.status_code == 401


def test_me_requires_valid_token(client):
    r = client.get("/api/v1/users/me")
    assert r.status_code == 401

    r = client.get("/api/v1/users/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert r.status_code == 401


def test_me_returns_profile(client, user_headers):
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "password123"},
    )
    assert r.status_code == 200, r.text
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.get("/api/v1/users/me", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"
    assert body["is_active"] is True


def test_refresh_rotates_and_logout_revokes(client, user_headers):
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    refresh = r.json()["refresh_token"]

    r = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 200, r.text
    refresh2 = r.json()["refresh_token"]
    assert refresh2 != refresh

    # old (rotated) token must no longer work
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 401

    r = client.post("/api/v1/auth/logout", json={"refresh_token": refresh2})
    assert r.status_code == 200

    r = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh2})
    assert r.status_code == 401


def test_refresh_invalid_token(client):
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": "garbage"})
    assert r.status_code == 401


@pytest.mark.parametrize("path", ["/api/v1/auth/", "/api/v1/nope/"])
def test_unknown_route_404(client, path):
    assert client.get(path).status_code == 404


def test_password_reset_flow(client):
    r = client.post("/api/v1/auth/reset-password", json={"email": "bob@example.com"})
    assert r.status_code == 200
    token = r.json().get("reset_token")
    assert token

    r = client.post(
        "/api/v1/auth/reset-password/confirm",
        json={"token": token, "new_password": "newpassword456"},
    )
    assert r.status_code == 200, r.text

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "newpassword456"},
    )
    assert r.status_code == 200

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "password123"},
    )
    assert r.status_code == 401


def test_password_reset_unknown_email_is_indistinguishable(client):
    r = client.post("/api/v1/auth/reset-password", json={"email": "ghost@example.com"})
    assert r.status_code == 200
    assert r.json().get("reset_token") is None
