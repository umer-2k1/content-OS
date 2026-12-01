"""Model selection reads the database first, then the environment."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_settings import get_effective_models


async def chat_model_for(db: AsyncSession, user_id: uuid.UUID) -> str:
    return (await get_effective_models(db, user_id)).chat


async def capture_model_for(db: AsyncSession, user_id: uuid.UUID) -> str:
    return (await get_effective_models(db, user_id)).capture
