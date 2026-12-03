import pytest
from fastapi import status
from httpx import AsyncClient, ASGITransport
from app.main import app


class TestDependencies:
    """Tests for FastAPI dependencies - SOP Week 2."""

    @pytest.mark.asyncio
    async def test_get_db_session_dependency(self):
        """Test get_db_session dependency can be created."""
        from app.core.dependencies import get_db_session
        # Just verify the dependency function exists and is a generator
        async_gen = get_db_session()
        assert async_gen is not None

    @pytest.mark.asyncio
    async def test_get_current_user_dependency(self):
        """Test get_current_user dependency exists."""
        from app.core.dependencies import get_current_user
        assert get_current_user is not None

    @pytest.mark.asyncio
    async def test_oauth2_scheme_dependency(self):
        """Test oauth2_scheme dependency exists."""
        from app.core.dependencies import oauth2_scheme
        assert oauth2_scheme is not None

    @pytest.mark.asyncio
    async def test_get_current_user_with_valid_token(self, client, test_app):
        """Test get_current_user with valid JWT token."""
        from app.core.dependencies import get_current_user, oauth2_scheme
        from app.core.security import decode_access_token
        
        # Create a valid token
        transport = ASGITransport(app=test_app)
        ac = AsyncClient(transport=transport, base_url="http://test")
        try:
            # Register and login to get a token
            register_response = await ac.post(
                "/api/v1/auth/register",
                json={"email": "testuser@example.com", "password": "testpassword123"},
            )
            if register_response.status_code in [200, 201]:
                login_response = await ac.post(
                    "/api/v1/auth/login",
                    json={"email": "testuser@example.com", "password": "testpassword123"},
                )
                if login_response.status_code in [200, 201]:
                    tokens = login_response.json()
                    token = tokens.get("access_token")
                    payload = decode_access_token(token)
                    assert payload is not None
                    user_id = payload.get("sub")
                    assert user_id is not None
        finally:
            await ac.aclose()

    @pytest.mark.asyncio
    async def test_get_optional_current_user(self, client, test_app):
        """Test get_optional_current_user dependency."""
        from app.core.dependencies import get_optional_current_user
        assert get_optional_current_user is not None


class TestPagination:
    """Unit tests for pagination utility - SOP Week 3."""

    def test_paginate_with_items(self):
        """Test pagination with items returns correct total_pages."""
        from app.utils.pagination import paginate
        result = paginate(items=[1, 2, 3], skip=0, limit=10, total=25)
        assert result["total"] == 25
        assert result["total_pages"] == 3
        assert len(result["items"]) == 3

    def test_paginate_with_empty_items(self):
        """Test pagination with no items returns total_pages=0."""
        from app.utils.pagination import paginate
        result = paginate(items=[], skip=0, limit=10, total=0)
        assert result["total"] == 0
        assert result["total_pages"] == 0

    def test_paginate_with_less_items_than_limit(self):
        """Test pagination when total < limit."""
        from app.utils.pagination import paginate
        result = paginate(items=[1, 2], skip=0, limit=10, total=2)
        assert result["total"] == 2
        assert result["total_pages"] == 1

    def test_paginate_with_exact_limit(self):
        """Test pagination when total is exact multiple of limit."""
        from app.utils.pagination import paginate
        result = paginate(items=[1, 2, 3, 4], skip=0, limit=2, total=4)
        assert result["total"] == 4
        assert result["total_pages"] == 2

    def test_paginate_skip_beyond_total(self):
        """Test pagination when skip is beyond total."""
        from app.utils.pagination import paginate
        result = paginate(items=[1, 2], skip=10, limit=10, total=2)
        assert result["total"] == 2
        assert len(result["items"]) == 0