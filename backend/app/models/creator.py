"""Creators worth studying, with one profile row per platform."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Computed,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.content import Platform


class Creator(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "creators"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    niche: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('simple', coalesce(name, '') || ' ' || coalesce(niche, '') || ' ' || "
            "coalesce(notes, ''))",
            persisted=True,
        ),
    )

    profiles: Mapped[list[CreatorProfile]] = relationship(
        back_populates="creator", cascade="all, delete-orphan", lazy="selectin"
    )


class CreatorProfile(Base, UUIDPrimaryKeyMixin):

    __tablename__ = "creator_profiles"
    __table_args__ = (
        UniqueConstraint("creator_id", "platform", "handle", name="uq_creator_profile"),
    )

    creator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("creators.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[Platform] = mapped_column(String(20), nullable=False)
    handle: Mapped[str] = mapped_column(String(160), nullable=False)
    profile_url: Mapped[str] = mapped_column(Text, nullable=False)
    follower_count: Mapped[int | None] = mapped_column(Integer)
    is_primary: Mapped[bool] = mapped_column(default=False, nullable=False)

    creator: Mapped[Creator] = relationship(back_populates="profiles")
