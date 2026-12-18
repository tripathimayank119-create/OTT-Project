"""Seed the local database with sample genres, platforms, titles and a demo user.

Usage: python seed.py
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.base import Base
from app.models.user import User
from app.models.genre import Genre
from app.models.platform import Platform
from app.models.title import Title
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

GENRES = [
    ("Action", "Explosions, chases and fight scenes"),
    ("Comedy", "Made to make you laugh"),
    ("Drama", "Character-driven stories"),
    ("Sci-Fi", "Science fiction and futuristic worlds"),
    ("Thriller", "Suspense that keeps you on the edge"),
    ("Documentary", "Non-fiction real-world stories"),
]

PLATFORMS = [
    ("Netflix", "netflix", "Stream movies and series"),
    ("Prime Video", "prime-video", "Amazon's streaming service"),
    ("Disney+", "disney-plus", "Disney, Pixar, Marvel and more"),
    ("HBO Max", "hbo-max", "HBO originals and Warner titles"),
    ("Hulu", "hulu", "TV shows, movies and originals"),
]

TITLES = [
    # (title, year, rating, minutes, genre, platform, featured, description)
    ("Stranger Things", 2016, 8.7, 51, "Sci-Fi", "netflix", True,
     "When a young boy vanishes, a small town uncovers a mystery involving secret experiments."),
    ("The Midnight Chase", 2021, 7.9, 118, "Thriller", "prime-video", False,
     "A detective races against the clock to stop a killer who only strikes at midnight."),
    ("Galaxy Bound", 2023, 8.2, 132, "Sci-Fi", "disney-plus", True,
     "A crew of misfits must pilot an old ship across uncharted space to save their home world."),
    ("Laugh Track", 2020, 7.1, 96, "Comedy", "hulu", False,
     "A washed-up sitcom writer gets one last shot at a comeback special."),
    ("Crown of Embers", 2019, 8.9, 58, "Drama", "hbo-max", True,
     "A royal family fractures as a succession crisis threatens to ignite a civil war."),
    ("Steel Monsoon", 2018, 7.4, 124, "Action", "netflix", False,
     "An ex-special forces operative returns home to face a crime syndicate."),
    ("Deep Blue Secrets", 2022, 8.0, 90, "Documentary", "prime-video", False,
     "Marine biologists uncover an untouched ecosystem beneath the Arctic ice."),
    ("Paper Planets", 2024, 7.6, 105, "Drama", "disney-plus", False,
     "Two estranged siblings rebuild their family observatory after a devastating storm."),
    ("The Last Roast", 2017, 7.2, 99, "Comedy", "hbo-max", False,
     "A celebrity chef loses everything and must run a failing small-town cafe."),
    ("Night Circuit", 2025, 8.4, 117, "Action", "hulu", True,
     "A underground racer uncovers a conspiracy wired into the city's power grid."),
    ("Silent Orbit", 2021, 7.8, 101, "Thriller", "netflix", False,
     "An astronaut stranded on a derelict station hears a voice that shouldn't exist."),
    ("Wild Chronicle", 2023, 8.6, 45, "Documentary", "disney-plus", False,
     "A year in the lives of the last snow leopards of the Himalayas."),
]


def main() -> None:
    engine = create_engine("sqlite:///./ott_aggregator.db")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        if session.query(Genre).count() > 0:
            print("Database already seeded, skipping.")
            return

        genres = {name: Genre(name=name, description=desc) for name, desc in GENRES}
        platforms = {
            slug: Platform(name=name, slug=slug, description=desc)
            for name, slug, desc in PLATFORMS
        }
        session.add_all(genres.values())
        session.add_all(platforms.values())
        session.flush()

        for title, year, rating, minutes, genre, platform, featured, desc in TITLES:
            session.add(
                Title(
                    title=title,
                    description=desc,
                    release_year=year,
                    rating=rating,
                    duration_minutes=minutes,
                    is_featured=featured,
                    genre_id=genres[genre].id,
                    platform_id=platforms[platform].id,
                )
            )

        session.add(
            User(
                email="demo@example.com",
                hashed_password=pwd_context.hash("demo1234"),
                is_active=True,
                is_superuser=True,
            )
        )
        session.commit()

    print("Seeded genres, platforms, titles and demo user (demo@example.com / demo1234).")


if __name__ == "__main__":
    main()
