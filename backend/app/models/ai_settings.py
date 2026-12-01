"""Per-owner AI model choice, with the environment as the fallback.

The database wins when a value is present, so changing a model in the app takes effect on
the next job without a redeploy. `.env` remains the bootstrap default.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import settings
from app.models.base import Base


class AISettings(Base):
    __tablename__ = "ai_settings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    default_chat_model: Mapped[str | None] = mapped_column(String(160))
    default_capture_model: Mapped[str | None] = mapped_column(String(160))
    temperature: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False, default=0.2)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


@dataclass(frozen=True)
class EffectiveModels:
    chat: str
    capture: str
    temperature: float


async def get_effective_models(db: AsyncSession, user_id: uuid.UUID) -> EffectiveModels:
    row = await db.get(AISettings, user_id)
    return EffectiveModels(
        chat=(row.default_chat_model if row else None) or settings.default_chat_model,
        capture=(row.default_capture_model if row else None) or settings.default_capture_model,
        temperature=float(row.temperature) if row else 0.2,
    )


async def save_models(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    chat_model: str | None,
    capture_model: str | None,
    temperature: float | None = None,
) -> AISettings:
    row = await db.get(AISettings, user_id)
    if row is None:
        row = AISettings(user_id=user_id)
        db.add(row)
    if chat_model is not None:
        row.default_chat_model = chat_model or None
    if capture_model is not None:
        row.default_capture_model = capture_model or None
    if temperature is not None:
        row.temperature = round(max(0.0, min(1.5, temperature)), 2)
    row.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(row)
    return row
