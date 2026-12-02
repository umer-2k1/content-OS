"""full text search columns and indexes

Revision ID: fts0001
Revises: b4289719cf40
Create Date: 2026-12-02

Ranked search beats ILIKE: it ignores stop words, stems, and orders by relevance.
Generated columns keep the index in sync without triggers.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "fts0001"
down_revision: str | None = "b4289719cf40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("create extension if not exists pg_trgm")

    # content: title + caption + summary + notes
    op.execute(
        """
        alter table content_items
        add column if not exists search_vector tsvector
        generated always as (
          to_tsvector(
            'simple',
            coalesce(title, '') || ' ' || coalesce(caption, '') || ' ' ||
            coalesce(summary, '') || ' ' || coalesce(notes, '') || ' ' ||
            coalesce(creator_name, '')
          )
        ) stored
        """
    )
    op.execute(
        "create index if not exists ix_content_search on content_items using gin (search_vector)"
    )
    op.execute(
        "create index if not exists ix_content_title_trgm on content_items using gin (title gin_trgm_ops)"
    )

    # notes
    op.execute(
        """
        alter table notes
        add column if not exists search_vector tsvector
        generated always as (
          to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(body_md, ''))
        ) stored
        """
    )
    op.execute("create index if not exists ix_note_search on notes using gin (search_vector)")

    # music
    op.execute(
        """
        alter table music_tracks
        add column if not exists search_vector tsvector
        generated always as (
          to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(artist, '') || ' ' ||
                      coalesce(usage_notes, ''))
        ) stored
        """
    )
    op.execute("create index if not exists ix_track_search on music_tracks using gin (search_vector)")

    # creators
    op.execute(
        """
        alter table creators
        add column if not exists search_vector tsvector
        generated always as (
          to_tsvector('simple', coalesce(name, '') || ' ' || coalesce(niche, '') || ' ' ||
                      coalesce(notes, ''))
        ) stored
        """
    )
    op.execute("create index if not exists ix_creator_search on creators using gin (search_vector)")


def downgrade() -> None:
    for table, index in (
        ("content_items", "ix_content_search"),
        ("notes", "ix_note_search"),
        ("music_tracks", "ix_track_search"),
        ("creators", "ix_creator_search"),
    ):
        op.execute(f"drop index if exists {index}")
        op.execute(f"alter table {table} drop column if exists search_vector")
    op.execute("drop index if exists ix_content_title_trgm")
