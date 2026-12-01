"""Pipeline aggregation: every stage with its cards, in one request.

The board is the most frequently opened screen, so it must not fire five queries.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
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
            .order_by(ContentItem.priority.desc(), ContentItem.updated_at.desc())
        )
    ).all()

    board: dict[str, list[dict]] = {stage.value: [] for stage in BOARD_STAGES}
    for item in rows:
        bucket = board.get(item.stage.value)
        if bucket is None or len(bucket) >= limit_per_stage:
            continue
        bucket.append(ContentOut.model_validate(item).model_dump(mode="json"))

    return {"stages": board, "counts": {name: len(cards) for name, cards in board.items()}}
