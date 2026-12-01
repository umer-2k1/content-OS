"""Pipeline aggregation: every stage with its cards, in one request.

The board is the most frequently opened screen, so it must not fire five queries.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentItem, ContentStage
from app.schemas.content import ContentOut

router = APIRouter(prefix="/pipeline")

BOARD_STAGES = (
    ContentStage.idea,
    ContentStage.recorded,
    ContentStage.editing,
    ContentStage.ready,
    ContentStage.published,
)


class PipelineBoard(dict):
    """Typed by convention: stage value -> list of cards."""


@router.get("")
async def get_board(
    limit_per_stage: int = Query(default=60, ge=1, le=200),
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    rows = (
        await db.scalars(
            select(ContentItem)
            .where(
                ContentItem.user_id == context.user.id,
                ContentItem.deleted_at.is_(None),
                ContentItem.stage.in_(list(BOARD_STAGES)),
            )
            .order_by(
                ContentItem.position.asc().nulls_last(),
                ContentItem.priority.desc(),
                ContentItem.updated_at.desc(),
            )
        )
    ).all()

    board: dict[str, list[dict]] = {stage.value: [] for stage in BOARD_STAGES}
    for item in rows:
        bucket = board.get(item.stage.value)
        if bucket is None or len(bucket) >= limit_per_stage:
            continue
        bucket.append(ContentOut.model_validate(item).model_dump(mode="json"))

    return {"stages": board, "counts": {name: len(cards) for name, cards in board.items()}}


class ReorderIn(BaseModel):
    stage: ContentStage
    ordered_ids: list[str]


@router.put("/reorder")
async def reorder(
    payload: ReorderIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    """Stores the manual order of one column.

    Only ids belonging to this owner and this stage are written, so a stale client cannot
    move somebody else's card or drag a card back out of its column.
    """
    updated = 0
    for index, raw_id in enumerate(payload.ordered_ids):
        try:
            item_id = uuid.UUID(raw_id)
        except ValueError:
            continue
        item = await db.get(ContentItem, item_id)
        if item is None or item.user_id != context.user.id or item.stage != payload.stage:
            continue
        item.position = index
        updated += 1
    await db.commit()
    return {"updated": updated}
