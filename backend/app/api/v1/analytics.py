"""Analytics: the numbers that answer "am I actually shipping?"."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentItem, ContentStage
from app.models.publishing import ContentPublishTarget, PublishState
from app.models.user import User

router = APIRouter(prefix="/analytics")


@router.get("")
async def analytics(
    weeks: int = Query(default=8, ge=4, le=26),
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    user = await db.get(User, context.user.id)
    tz = ZoneInfo(user.timezone if user else "Asia/Karachi")
    now = datetime.now(UTC)

    items = (
        await db.scalars(
            select(ContentItem).where(
                ContentItem.user_id == context.user.id, ContentItem.deleted_at.is_(None)
            )
        )
    ).all()

    by_stage = {stage.value: 0 for stage in ContentStage}
    by_platform: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    for item in items:
        by_stage[item.stage.value] = by_stage.get(item.stage.value, 0) + 1
        by_platform[item.source_platform.value] = by_platform.get(item.source_platform.value, 0) + 1
        by_priority[item.priority.value] = by_priority.get(item.priority.value, 0) + 1

    # captures per week, newest last, including empty weeks so the trend is honest
    series: list[dict] = []
    for offset in range(weeks - 1, -1, -1):
        end = now - timedelta(days=7 * offset)
        start = end - timedelta(days=7)
        count = sum(1 for item in items if start <= item.created_at <= end)
        published = sum(
            1
            for item in items
            if item.stage is ContentStage.published and start <= item.updated_at <= end
        )
        series.append({"week_start": start.date().isoformat(), "captured": count, "published": published})

    targets = (
        await db.scalars(
            select(ContentPublishTarget).where(
                ContentPublishTarget.content_item_id.in_([item.id for item in items] or [])
            )
        )
    ).all()
    published_by_platform: dict[str, int] = {}
    for target in targets:
        if target.state is PublishState.published:
            key = target.account.platform.value
            published_by_platform[key] = published_by_platform.get(key, 0) + 1

    today = datetime.now(tz).date()
    overdue = sum(
        1
        for item in items
        if item.due_at
        and item.stage not in {ContentStage.published, ContentStage.archived}
        and item.due_at.astimezone(tz).date() < today
    )

    stalled = sum(
        1
        for item in items
        if item.stage in {ContentStage.recorded, ContentStage.editing}
        and (now - item.updated_at).days >= 7
    )

    creators = {}
    for item in items:
        if item.creator_name:
            creators[item.creator_name] = creators.get(item.creator_name, 0) + 1
    top_creators = sorted(creators.items(), key=lambda pair: pair[1], reverse=True)[:5]

    return {
        "totals": {
            "items": len(items),
            "published": by_stage.get("published", 0),
            "overdue": overdue,
            "stalled": stalled,
            "with_ai": sum(1 for item in items if item.processing.value == "done"),
        },
        "by_stage": by_stage,
        "by_platform": by_platform,
        "by_priority": by_priority,
        "published_by_platform": published_by_platform,
        "weekly": series,
        "top_creators": [{"name": name, "count": count} for name, count in top_creators],
        "generated_at": datetime.now(UTC).isoformat(),
    }
