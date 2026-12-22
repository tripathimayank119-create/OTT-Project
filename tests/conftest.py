"""Test configuration.

Environment variables MUST be set before any `app.*` import, because the
settings object and database engine are created at import time.
"""

import os
import pathlib
import tempfile

_tmpdir = tempfile.mkdtemp(prefix="ott_test_")
_db_path = (pathlib.Path(_tmpdir) / "test.db").as_posix()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_db_path}"
os.environ["ENVIRONMENT"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"
os.environ["RATE_LIMIT_REGISTER"] = "1000"
os.environ["RATE_LIMIT_LOGIN"] = "1000"
os.environ["CREATE_TABLES_ON_STARTUP"] = "true"

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    """Application client with lifespan (creates tables) running."""
    from app.main import app

    with TestClient(app) as c:
        yield c


async def _set_role(email: str, role: str) -> None:
    """Promote/demote a user using an isolated engine (no cross-loop reuse)."""
    from sqlalchemy import update

    from app.models.user import User

    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(os.environ["DATABASE_URL"])
    try:
        async with engine.begin() as conn:
            await conn.execute(update(User).where(User.email == email).values(role=role))
    finally:
        await engine.dispose()


def _register(client: TestClient, username: str, email: str, password: str = "password123") -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture(scope="session")
def admin_headers(client):
    """Register the admin user, promote it, and return auth headers."""
    import asyncio

    tokens = _register(client, "admin", "admin@example.com", "adminpass123")
    asyncio.run(_set_role("admin@example.com", "admin"))
    return {"Authorization": f"Bearer {tokens['access_token']}"}


@pytest.fixture(scope="session")
def user_headers(client):
    """Auth headers for a regular (non-admin) user."""
    tokens = _register(client, "alice", "alice@example.com")
    return {"Authorization": f"Bearer {tokens['access_token']}"}
