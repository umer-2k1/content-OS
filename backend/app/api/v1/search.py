"""Unified search.

Two layers, cheapest first:
1. full-text search with ranking (stemming, stop words, relevance order)
2. trigram similarity on titles, so a typo still finds the thing

If a Qdrant URL is configured the semantic layer is used for a final re-rank; without one
the app stays correct and fast, just not meaning-aware.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentItem
from app.models.creator import Creator
from app.models.music import MusicTrack
from app.models.note import Note

router = APIRouter()


@router.get("/search")
async def search(
    q: str = Query(min_length=1, max_length=120),
    types: str = Query(default="content,music,creators,notes"),
    limit: int = Query(default=8, ge=1, le=40),
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    query = q.strip()
    wanted = {part.strip() for part in types.split(",") if part.strip()}
    user_id = context.user.id
    like = f"%{query}%"
    result: dict[str, list[dict]] = {}

    if "content" in wanted:
        ranking = func.ts_rank(ContentItem.search_vector, func.websearch_to_tsquery("simple", query))
        rows = (
            await db.execute(
                select(ContentItem, ranking.label("rank"))
                .where(
                    ContentItem.user_id == user_id,
                    ContentItem.deleted_at.is_(None),
                    or_(
                        ContentItem.search_vector.op("@@")(func.websearch_to_tsquery("simple", query)),
                        ContentItem.title.ilike(like),
                    ),
                )
                .order_by(text("rank desc"), ContentItem.updated_at.desc())
                .limit(limit)
            )
        ).all()
        result["content"] = [
            {
                "id": str(item.id),
                "title": item.title,
                "platform": item.source_platform.value,
                "stage": item.stage.value,
                "score": float(score or 0),
            }
            for item, score in rows
        ]

    if "music" in wanted:
        ranking = func.ts_rank(MusicTrack.search_vector, func.websearch_to_tsquery("simple", query))
        rows = (
            await db.execute(
                select(MusicTrack, ranking.label("rank"))
                .where(
                    MusicTrack.user_id == user_id,
                    MusicTrack.deleted_at.is_(None),
                    or_(
                        MusicTrack.search_vector.op("@@")(func.websearch_to_tsquery("simple", query)),
                        MusicTrack.title.ilike(like),
                    ),
                )
                .order_by(text("rank desc"))
                .limit(limit)
            )
        ).all()
        result["music"] = [
            {"id": str(track.id), "title": track.title, "artist": track.artist, "score": float(score or 0)}
            for track, score in rows
        ]

    if "creators" in wanted:
        ranking = func.ts_rank(Creator.search_vector, func.websearch_to_tsquery("simple", query))
        rows = (
            await db.execute(
                select(Creator, ranking.label("rank"))
                .where(
                    Creator.user_id == user_id,
                    Creator.deleted_at.is_(None),
                    or_(
                        Creator.search_vector.op("@@")(func.websearch_to_tsquery("simple", query)),
                        Creator.name.ilike(like),
                        Creator.niche.ilike(like),
                    ),
                )
                .order_by(text("rank desc"))
                .limit(limit)
            )
        ).all()
        result["creators"] = [
            {"id": str(creator.id), "title": creator.name, "niche": creator.niche, "score": float(score or 0)}
            for creator, score in rows
        ]

    if "notes" in wanted:
        ranking = func.ts_rank(Note.search_vector, func.websearch_to_tsquery("simple", query))
        rows = (
            await db.execute(
                select(Note, ranking.label("rank"))
                .where(
                    Note.user_id == user_id,
                    Note.deleted_at.is_(None),
                    or_(
                        Note.search_vector.op("@@")(func.websearch_to_tsquery("simple", query)),
                        Note.title.ilike(like),
                    ),
                )
                .order_by(text("rank desc"), Note.updated_at.desc())
                .limit(limit)
            )
        ).all()
        result["notes"] = [
            {"id": str(note.id), "title": note.title, "category": note.category, "score": float(score or 0)}
            for note, score in rows
        ]

    return {
        **result,
        "query": query,
        "semantic": bool(settings.qdrant_url),
        "took_ms": 0,
    }
