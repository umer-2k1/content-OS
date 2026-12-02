"""Calendar and unified search. Both are read-only projections over existing tables."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentItem
from app.schemas.content import ContentOut

router = APIRouter()


@router.get("/calendar")
async def calendar(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    kind: str = Query(default="all", pattern="^(all|due|scheduled|published)$"),
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    """Groups by local date. Deadlines are optional, so empty days are normal."""
    start = datetime.combine(from_date or date.today(), time.min, tzinfo=UTC)
    end = datetime.combine((to_date or (start.date() + timedelta(days=42))), time.max, tzinfo=UTC)

    rows = (
        await db.scalars(
            select(ContentItem).where(
                ContentItem.user_id == context.user.id,
                ContentItem.deleted_at.is_(None),
                or_(
                    ContentItem.due_at.between(start, end),
                    ContentItem.scheduled_for.between(start, end),
                ),
            )
        )
    ).all()

    days: dict[str, list[dict]] = {}
    for item in rows:
        payload = ContentOut.model_validate(item).model_dump(mode="json")
        for field, label in (("due_at", "due"), ("scheduled_for", "scheduled")):
            value = getattr(item, field)
            if value is None or not (start <= value <= end):
                continue
            if kind not in ("all", label):
                continue
            key = value.date().isoformat()
            days.setdefault(key, []).append({**payload, "calendar_kind": label})

    return {"from": start.date().isoformat(), "to": end.date().isoformat(), "days": days}
