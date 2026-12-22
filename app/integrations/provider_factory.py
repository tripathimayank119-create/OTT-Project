"""TMDB provider factory."""

from typing import Optional, Type

from app.core.config import settings
from app.integrations.base_provider import BaseProvider
from app.integrations.tmdb_provider import TMDBProvider

_registry: dict = {}


def register_provider(name: str, provider_class: Type[BaseProvider]) -> None:
    """Register a provider implementation under a name."""
    _registry[name] = provider_class


def get_provider(name: str = "tmdb") -> Optional[BaseProvider]:
    """Return a provider instance by name, or None when unconfigured."""
    if name not in _registry:
        return None
    provider_class = _registry[name]
    if issubclass(provider_class, TMDBProvider):
        if not settings.TMDB_API_KEY:
            return None
        return provider_class(api_key=settings.TMDB_API_KEY)
    return provider_class()


register_provider("tmdb", TMDBProvider)
