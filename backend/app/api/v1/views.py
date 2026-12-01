"""Calendar and unified search. Both are read-only projections over existing tables."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentItem
from app.models.creator import Creator
from app.models.music import MusicTrack
from app.models.note import Note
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


@router.get("/search")
async def search(
    q: str = Query(min_length=1, max_length=120),
    types: str = Query(default="content,music,creators,notes"),
    limit: int = Query(default=8, ge=1, le=30),
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    pattern = f"%{q.strip()}%"
    wanted = {part.strip() for part in types.split(",") if part.strip()}
    user_id = context.user.id
    result: dict[str, list[dict]] = {}

    if "content" in wanted:
        rows = (
            await db.scalars(
                select(ContentItem)
                .where(
                    ContentItem.user_id == user_id,
                    ContentItem.deleted_at.is_(None),
                    or_(
                        ContentItem.title.ilike(pattern),
                        ContentItem.caption.ilike(pattern),
                        ContentItem.summary.ilike(pattern),
                        ContentItem.creator_name.ilike(pattern),
                    ),
                )
                .limit(limit)
            )
        ).all()
        result["content"] = [
            {"id": str(row.id), "title": row.title, "platform": row.source_platform.value}
            for row in rows
        ]

    if "music" in wanted:
        rows = (
            await db.scalars(
                select(MusicTrack)
                .where(
                    MusicTrack.user_id == user_id,
                    MusicTrack.deleted_at.is_(None),
                    or_(MusicTrack.title.ilike(pattern), MusicTrack.artist.ilike(pattern)),
                )
                .limit(limit)
            )
        ).all()
        result["music"] = [{"id": str(row.id), "title": row.title, "artist": row.artist} for row in rows]

    if "creators" in wanted:
        rows = (
            await db.scalars(
                select(Creator)
                .where(
                    Creator.user_id == user_id,
                    Creator.deleted_at.is_(None),
                    or_(Creator.name.ilike(pattern), Creator.niche.ilike(pattern)),
                )
                .limit(limit)
            )
        ).all()
        result["creators"] = [{"id": str(row.id), "title": row.name, "niche": row.niche} for row in rows]

    if "notes" in wanted:
        rows = (
            await db.scalars(
                select(Note)
                .where(
                    Note.user_id == user_id,
                    Note.deleted_at.is_(None),
                    or_(Note.title.ilike(pattern), Note.body_md.ilike(pattern)),
                )
                .limit(limit)
            )
        ).all()
        result["notes"] = [{"id": str(row.id), "title": row.title, "category": row.category} for row in rows]

    return {**result, "took_ms": 0}
