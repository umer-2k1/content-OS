"""Publishing destinations and per-destination state.

"Posted on Instagram but not on YouTube" is a first-class fact here, not a boolean,
because that is exactly the thing the owner forgets.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.content import Platform


class PublishState(str, enum.Enum):
    not_uploaded = "not_uploaded"
    scheduled = "scheduled"
    published = "published"


class SocialAccount(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "social_accounts"
    __table_args__ = (UniqueConstraint("user_id", "platform", "handle", name="uq_account_handle"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    platform: Mapped[Platform] = mapped_column(
        Enum(Platform, name="platform", native_enum=False, length=20), nullable=False
    )
    handle: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(160))
    profile_url: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class ContentPublishTarget(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "content_publish_targets"
    __table_args__ = (
        UniqueConstraint("content_item_id", "social_account_id", name="uq_target_pair"),
    )

    content_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    social_account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_accounts.id", ondelete="CASCADE"), nullable=False
    )
    state: Mapped[PublishState] = mapped_column(
        Enum(PublishState, name="publish_state", native_enum=False, length=20),
        nullable=False,
        default=PublishState.not_uploaded,
    )
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_url: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    account: Mapped[SocialAccount] = relationship(lazy="joined")
