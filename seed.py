"""Seed the local database with sample genres, platforms, titles and a demo user.

Usage: python seed.py
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.base import Base
from app.models.user import User
from app.models.genre import Genre
from app.models.platform import Platform
from app.models.title import Title

GENRES = [
    ("Action", "action", "Explosions, chases and fight scenes"),
    ("Comedy", "comedy", "Made to make you laugh"),
    ("Drama", "drama", "Character-driven stories"),
    ("Sci-Fi", "sci-fi", "Science fiction and futuristic worlds"),
    ("Thriller", "thriller", "Suspense that keeps you on the edge"),
    ("Documentary", "documentary", "Non-fiction real-world stories"),
]

PLATFORMS = [
    ("Netflix", "netflix", "Stream movies and series"),
    ("Prime Video", "prime-video", "Amazon's streaming service"),
    ("Disney+", "disney-plus", "Disney, Pixar, Marvel and more"),
    ("HBO Max", "hbo-max", "HBO originals and Warner titles"),
    ("Hulu", "hulu", "TV shows, movies and originals"),
]

TITLES = [
    # (title, year, rating, genre, platform, description)
    ("Stranger Things", 2016, 8.7, "Sci-Fi", "netflix",
     "When a young boy vanishes, a small town uncovers a mystery involving secret experiments."),
    ("The Midnight Chase", 2021, 7.9, "Thriller", "prime-video",
     "A detective races against the clock to stop a killer who only strikes at midnight."),
    ("Galaxy Bound", 2023, 8.2, "Sci-Fi", "disney-plus",
     "A crew of misfits must pilot an old ship across uncharted space to save their home world."),
    ("Laugh Track", 2020, 7.1, "Comedy", "hulu",
     "A washed-up sitcom writer gets one last shot at a comeback special."),
    ("Crown of Embers", 2019, 8.9, "Drama", "hbo-max",
     "A royal family fractures as a succession crisis threatens to ignite a civil war."),
    ("Steel Monsoon", 2018, 7.4, "Action", "netflix",
     "An ex-special forces operative returns home to face a crime syndicate."),
    ("Deep Blue Secrets", 2022, 8.0, "Documentary", "prime-video",
     "Marine biologists uncover an untouched ecosystem beneath the Arctic ice."),
    ("Paper Planets", 2024, 7.6, "Drama", "disney-plus",
     "Two estranged siblings rebuild their family observatory after a devastating storm."),
    ("The Last Roast", 2017, 7.2, "Comedy", "hbo-max",
     "A celebrity chef loses everything and must run a failing small-town cafe."),
    ("Night Circuit", 2025, 8.4, "Action", "hulu",
     "A underground racer uncovers a conspiracy wired into the city's power grid."),
    ("Silent Orbit", 2021, 7.8, "Thriller", "netflix",
     "An astronaut stranded on a derelict station hears a voice that shouldn't exist."),
    ("Wild Chronicle", 2023, 8.6, "Documentary", "disney-plus",
     "A year in the lives of the last snow leopards of the Himalayas."),
]


def main() -> None:
    engine = create_engine("sqlite:///./ott_aggregator.db")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        if session.query(Genre).count() > 0:
            print("Database already seeded, skipping.")
            return

        genres = {slug: Genre(name=name, slug=slug) for name, slug, _desc in GENRES}
        platforms = {slug: Platform(name=name, slug=slug) for name, slug, _desc in PLATFORMS}
        session.add_all(genres.values())
        session.add_all(platforms.values())
        session.flush()

        for title, year, rating, genre, platform, desc in TITLES:
            item = Title(
                title=title,
                description=desc,
                release_year=year,
                rating=rating,
                content_type="movie",
            )
            item.genres.append(genres[genre])
            item.platforms.append(platforms[platform])
            session.add(item)

        session.add(
            User(
                username="demo",
                email="demo@example.com",
                hashed_password=hash_password("demo1234"),
                is_active=True,
                is_verified=True,
                role="admin",
            )
        )
        session.commit()

    print("Seeded genres, platforms, titles and demo user (demo@example.com / demo1234).")


if __name__ == "__main__":
    main()
