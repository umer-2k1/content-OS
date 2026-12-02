"""Music library: reusable tracks with the reason they work."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.content import Platform, ProcessingState


class MusicTrack(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "music_tracks"
    __table_args__ = (
        UniqueConstraint("user_id", "source_url_normalized", name="uq_track_url"),
        Index("ix_track_mood", "user_id", "mood"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    artist: Mapped[str | None] = mapped_column(String(200))
    source_platform: Mapped[Platform] = mapped_column(
        String(20), nullable=False, default="other"
    )
    source_url: Mapped[str | None] = mapped_column(Text)
    source_url_normalized: Mapped[str | None] = mapped_column(Text)
    genre: Mapped[str | None] = mapped_column(String(80))
    mood: Mapped[str | None] = mapped_column(String(80))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    artwork_url: Mapped[str | None] = mapped_column(Text)
    usage_notes: Mapped[str | None] = mapped_column(Text)
    personal_rating: Mapped[int | None] = mapped_column(SmallInteger)
    is_favorite: Mapped[bool] = mapped_column(default=False, nullable=False)
    ai_meta: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    ai_state: Mapped[ProcessingState] = mapped_column(
        String(20), nullable=False, default="pending"
    )
    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(artist, '') || ' ' || "
            "coalesce(usage_notes, ''))",
            persisted=True,
        ),
    )

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ContentMusic(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "content_music"
    __table_args__ = (
        UniqueConstraint("content_item_id", "music_track_id", name="uq_content_music"),
    )

    content_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False
    )
    music_track_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("music_tracks.id", ondelete="CASCADE"), nullable=False
    )
    usage_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default="now()"
    )
