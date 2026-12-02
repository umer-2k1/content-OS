"""Content item: the central object of the product.

A saved reference and a produced video are the same row at different stages, so the
pipeline never needs a copy step.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Computed,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ContentStage(str, enum.Enum):
    idea = "idea"
    recorded = "recorded"
    editing = "editing"
    ready = "ready"
    published = "published"
    archived = "archived"


class Priority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


class ProcessingState(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"
    skipped = "skipped"


class Platform(str, enum.Enum):
    instagram = "instagram"
    youtube = "youtube"
    twitter = "twitter"
    tiktok = "tiktok"
    other = "other"


class SourceKind(str, enum.Enum):
    reel = "reel"
    video = "video"
    short = "short"
    post = "post"
    thread = "thread"
    article = "article"
    other = "other"


class ContentItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "content_items"
    __table_args__ = (
        UniqueConstraint("user_id", "source_url_normalized", name="uq_content_user_url"),
        Index("ix_content_stage_priority_due", "user_id", "stage", "priority", "due_at"),
        Index("ix_content_scheduled", "user_id", "scheduled_for"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(64))

    source_platform: Mapped[Platform] = mapped_column(
        Enum(Platform, name="platform", native_enum=False, length=20), nullable=False
    )
    source_kind: Mapped[SourceKind] = mapped_column(
        Enum(SourceKind, name="source_kind", native_enum=False, length=20),
        nullable=False,
        default=SourceKind.reel,
    )
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_url_normalized: Mapped[str] = mapped_column(Text, nullable=False)
    source_media_id: Mapped[str | None] = mapped_column(String(64))

    creator_name: Mapped[str | None] = mapped_column(String(160))
    creator_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    caption: Mapped[str | None] = mapped_column(Text)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)
    thumbnail_key: Mapped[str | None] = mapped_column(String(300))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    summary: Mapped[str | None] = mapped_column(Text)
    hook: Mapped[str | None] = mapped_column(Text)
    concept: Mapped[str | None] = mapped_column(Text)
    adaptation: Mapped[str | None] = mapped_column(Text)
    ai_meta: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    scraper_raw: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    stage: Mapped[ContentStage] = mapped_column(
        Enum(ContentStage, name="content_stage", native_enum=False, length=20),
        nullable=False,
        default=ContentStage.idea,
        index=True,
    )
    priority: Mapped[Priority] = mapped_column(
        Enum(Priority, name="priority", native_enum=False, length=20),
        nullable=False,
        default=Priority.medium,
    )
    processing: Mapped[ProcessingState] = mapped_column(
        Enum(ProcessingState, name="processing_state", native_enum=False, length=20),
        nullable=False,
        default=ProcessingState.pending,
    )
    processing_error: Mapped[str | None] = mapped_column(Text)

    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    why_saved: Mapped[str | None] = mapped_column(Text)
    # manual order inside a kanban column; null means "not placed yet"
    position: Mapped[int | None] = mapped_column(Integer, index=True)

    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    # generated column, mirrored from the migration; read-only in the ORM
    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('simple', coalesce(title, '') || ' ' || coalesce(caption, '') || ' ' || "
            "coalesce(summary, '') || ' ' || coalesce(notes, '') || ' ' || coalesce(creator_name, ''))",
            persisted=True,
        ),
    )

    stage_events: Mapped[list[ContentStageEvent]] = relationship(
        back_populates="content_item", cascade="all, delete-orphan", order_by="ContentStageEvent.created_at.desc()"
    )


class ContentStageEvent(Base, UUIDPrimaryKeyMixin):
    """Append-only audit trail: who moved what, when, and why."""

    __tablename__ = "content_stage_events"
    __table_args__ = (Index("ix_stage_event_item_time", "content_item_id", "created_at"),)

    content_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False
    )
    from_stage: Mapped[ContentStage | None] = mapped_column(
        Enum(ContentStage, name="content_stage", native_enum=False, length=20)
    )
    to_stage: Mapped[ContentStage] = mapped_column(
        Enum(ContentStage, name="content_stage", native_enum=False, length=20), nullable=False
    )
    changed_by: Mapped[str] = mapped_column(String(32), nullable=False, default="owner")
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )

    content_item: Mapped[ContentItem] = relationship(back_populates="stage_events")
