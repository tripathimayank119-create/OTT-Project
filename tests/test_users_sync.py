"""User management and sync endpoint tests."""


def test_admin_can_list_users(client, admin_headers, user_headers):
    r = client.get("/api/v1/users/", headers=admin_headers)
    assert r.status_code == 200
    usernames = {u["username"] for u in r.json()}
    assert {"admin", "alice"} <= usernames


def test_non_admin_cannot_list_users(client, user_headers):
    r = client.get("/api/v1/users/", headers=user_headers)
    assert r.status_code == 403


def test_update_profile(client, user_headers):
    r = client.put("/api/v1/users/me", json={"username": "alice_updated"}, headers=user_headers)
    assert r.status_code == 200, r.text
    assert r.json()["username"] == "alice_updated"

    r = client.get("/api/v1/users/me", headers=user_headers)
    assert r.json()["username"] == "alice_updated"


def test_update_profile_email_conflict(client, user_headers, admin_headers):
    r = client.put(
        "/api/v1/users/me",
        json={"email": "admin@example.com"},
        headers=user_headers,
    )
    assert r.status_code == 409


def test_update_profile_validation(client, user_headers):
    r = client.put("/api/v1/users/me", json={"username": "x"}, headers=user_headers)
    assert r.status_code == 422


def test_sync_status_requires_admin(client, user_headers):
    r = client.get("/api/v1/sync/status", headers=user_headers)
    assert r.status_code == 403


def test_sync_status_admin(client, admin_headers):
    r = client.get("/api/v1/sync/status", headers=admin_headers)
    assert r.status_code == 200
    assert "jobs" in r.json()


def test_sync_history_admin(client, admin_headers):
    r = client.get("/api/v1/sync/history", headers=admin_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_sync_start_graceful_without_broker(client, admin_headers):
    """Broker down must fall back to in-process sync (202), never a 500."""
    r = client.post("/api/v1/sync/start", headers=admin_headers)
    assert r.status_code == 202, r.text
    assert r.json()["message"] in ("Sync task queued", "Sync task started in background")


def test_sync_start_requires_admin(client, user_headers):
    r = client.post("/api/v1/sync/start", headers=user_headers)
    assert r.status_code == 403
