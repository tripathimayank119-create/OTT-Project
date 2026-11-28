from app.utils.pagination import paginate


class TestPagination:
    """Unit tests for pagination utility."""

    def test_paginate_with_items(self):
        """Test pagination with items returns correct total_pages."""
        result = paginate(items=[1, 2, 3], skip=0, limit=10, total=25)
        assert result["total"] == 25
        assert result["total_pages"] == 3
        assert len(result["items"]) == 3

    def test_paginate_with_empty_items(self):
        """Test pagination with no items returns total_pages=0."""
        result = paginate(items=[], skip=0, limit=10, total=0)
        assert result["total"] == 0
        assert result["total_pages"] == 0

    def test_paginate_with_less_items_than_limit(self):
        """Test pagination when total < limit."""
        result = paginate(items=[1, 2], skip=0, limit=10, total=2)
        assert result["total"] == 2
        assert result["total_pages"] == 1

    def test_paginate_with_exact_limit(self):
        """Test pagination when total is exact multiple of limit."""
        result = paginate(items=[1, 2, 3, 4], skip=0, limit=2, total=4)
        assert result["total"] == 4
        assert result["total_pages"] == 2