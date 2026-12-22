"""v2 schema rewrite: username/role users, slugged genres, many-to-many
title relations, refresh tokens.

The v1 schema (single genre_id/platform_id FKs, is_superuser, no slugs) is
structurally incompatible with the v2 models, so the tables are rebuilt from
the model metadata. v1 data can be re-seeded with ``python seed.py`` or the
synchronization worker.

Revision ID: 20261222_v2
Revises: 20261114_initial
Create Date: 2026-12-22 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "20261222_v2"
down_revision = "20261114_initial"
branch_labels = None
depends_on_table = None

# children first so foreign keys never block a drop
_V1_TABLES = [
    "title_genres",
    "title_platforms",
    "refresh_tokens",
    "titles",
    "platforms",
    "genres",
    "users",
]


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())
    for table in _V1_TABLES:
        if table in existing:
            op.drop_table(table)

    # rebuild every table from the current model metadata
    from app import models  # noqa: F401  (register tables)
    from app.database.base import Base

    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    # irreversible schema rewrite; restore from backup if rollback is needed
    raise RuntimeError("Downgrade from the v2 schema is not supported")
