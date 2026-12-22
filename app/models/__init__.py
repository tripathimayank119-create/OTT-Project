"""Model package: import all models so metadata is populated."""

from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.genre import Genre
from app.models.platform import Platform
from app.models.title import Title, TitleGenre, TitlePlatform

__all__ = ["User", "RefreshToken", "Genre", "Platform", "Title", "TitleGenre", "TitlePlatform"]
