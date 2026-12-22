"""Health, root and middleware tests."""


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "healthy"
    assert body["service"]


def test_health_live(client):
    r = client.get("/api/v1/health/live")
    assert r.status_code == 200
    assert r.json() == {"status": "alive"}


def test_health_overall(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("healthy", "degraded")
    assert body["database"] is True
    assert isinstance(body["redis"], bool)


def test_health_ready_structure(client):
    r = client.get("/api/v1/health/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("ready", "unavailable")
    assert "database" in body and "redis" in body


def test_request_id_header_echoed(client):
    r = client.get("/", headers={"X-Request-ID": "test-req-123"})
    assert r.status_code == 200
    assert r.headers.get("X-Request-ID") == "test-req-123"


def test_request_id_generated_when_missing(client):
    r = client.get("/")
    assert r.headers.get("X-Request-ID")


def test_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
