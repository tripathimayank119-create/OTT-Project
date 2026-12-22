"""Title and join-table models."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class TitleGenre(Base):
    __tablename__ = "title_genres"

    title_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("titles.id", ondelete="CASCADE"), primary_key=True
    )
    genre_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True
    )


class TitlePlatform(Base):
    __tablename__ = "title_platforms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("titles.id", ondelete="CASCADE"), nullable=False
    )
    platform_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False
    )
    availability: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")


class Title(Base):
    __tablename__ = "titles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, unique=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_type: Mapped[str] = mapped_column(String(20), nullable=False, default="movie")
    release_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    rating: Mapped[Optional[float]] = mapped_column(Numeric(3, 1), nullable=True)
    poster_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    backdrop_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    language: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    genres: Mapped[List["Genre"]] = relationship(
        "Genre", secondary="title_genres", back_populates="titles"
    )

    platforms: Mapped[List["Platform"]] = relationship(
        "Platform", secondary="title_platforms", back_populates="titles"
    )
