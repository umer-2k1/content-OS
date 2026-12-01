"""Content service: every read and write goes through here, never through routes."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Sequence

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.content import (
    ContentItem,
    ContentStage,
    ContentStageEvent,
    Priority,
    ProcessingState,
)
from app.models.user import User
from app.services.urls import parse_url


class ContentError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


async def find_by_url(db: AsyncSession, user_id: uuid.UUID, url: str) -> ContentItem | None:
    """Duplicate check. Uses the normalised form so tracking params do not defeat it."""
    try:
        normalized = parse_url(url).normalized
    except Exception:
        normalized = url
    return (
        await db.scalars(
            select(ContentItem).where(
                ContentItem.user_id == user_id,
                ContentItem.source_url_normalized == normalized,
                ContentItem.deleted_at.is_(None),
            )
        )
    ).first()


async def create_item(
    db: AsyncSession,
    user: User,
    *,
    url: str,
    title: str | None = None,
    notes: str | None = None,
    why_saved: str | None = None,
    stage: ContentStage = ContentStage.idea,
    priority: Priority = Priority.medium,
) -> ContentItem:
    """Creates a placeholder card immediately; enrichment fills it later.

    Dedupe raises instead of silently creating a second row.
    """
    parsed = parse_url(url)
    existing = await find_by_url(db, user.id, url)
    if existing is not None:
        raise ContentError("duplicate", f"Already saved as {existing.slug or existing.id}")

    item = ContentItem(
        user_id=user.id,
        title=(title or "Untitled reference")[:300],
        source_platform=parsed.platform,
        source_kind=parsed.kind,
        source_url=parsed.url,
        source_url_normalized=parsed.normalized,
        source_media_id=parsed.media_id,
        stage=stage,
        priority=priority,
        notes=notes,
        why_saved=why_saved,
    )
    db.add(item)
    await db.flush()
    item.slug = f"reel-{await _next_sequence(db, user.id)}"
    db.add(
        ContentStageEvent(
            content_item_id=item.id,
            from_stage=None,
            to_stage=stage,
            changed_by="owner",
            reason="created",
        )
    )
    await db.commit()
    await db.refresh(item)
    return item


async def _next_sequence(db: AsyncSession, user_id: uuid.UUID) -> int:
    total = await db.scalar(
        select(func.count()).select_from(ContentItem).where(ContentItem.user_id == user_id)
    )
    return int(total or 0) + 100


def _not_deleted(stmt: Select, *, include_archived: bool) -> Select:
    stmt = stmt.where(ContentItem.deleted_at.is_(None))
    if not include_archived:
        stmt = stmt.where(ContentItem.stage != ContentStage.archived)
    return stmt


async def list_items(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    stages: Sequence[ContentStage] | None = None,
    priorities: Sequence[Priority] | None = None,
    platform: str | None = None,
    search: str | None = None,
    include_archived: bool = False,
    limit: int = 50,
    cursor: str | None = None,
) -> tuple[list[ContentItem], str | None]:
    """Keyset pagination on (updated_at, id) so a card moving does not repeat rows."""
    stmt = select(ContentItem).where(ContentItem.user_id == user_id)
    stmt = _not_deleted(stmt, include_archived=include_archived)

    if stages:
        stmt = stmt.where(ContentItem.stage.in_(list(stages)))
    if priorities:
        stmt = stmt.where(ContentItem.priority.in_(list(priorities)))
    if platform:
        stmt = stmt.where(ContentItem.source_platform == platform)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                ContentItem.title.ilike(pattern),
                ContentItem.caption.ilike(pattern),
                ContentItem.summary.ilike(pattern),
                ContentItem.creator_name.ilike(pattern),
                ContentItem.notes.ilike(pattern),
            )
        )
    if cursor:
        try:
            raw_updated, raw_id = cursor.split("|", 1)
            cursor_updated = datetime.fromisoformat(raw_updated)
            cursor_id = uuid.UUID(raw_id)
        except (ValueError, AttributeError):
            raise ContentError("invalid_cursor", "Malformed cursor") from None
        stmt = stmt.where(
            or_(
                ContentItem.updated_at < cursor_updated,
                (ContentItem.updated_at == cursor_updated) & (ContentItem.id < cursor_id),
            )
        )

    stmt = stmt.order_by(ContentItem.updated_at.desc(), ContentItem.id.desc()).limit(limit + 1)
    rows = list((await db.scalars(stmt)).all())

    next_cursor = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = f"{last.updated_at.isoformat()}|{last.id}"
    return rows, next_cursor


async def get_item(db: AsyncSession, user_id: uuid.UUID, item_id: uuid.UUID) -> ContentItem:
    item = (
        await db.scalars(
            select(ContentItem)
            .options(selectinload(ContentItem.stage_events))
            .where(
                ContentItem.id == item_id,
                ContentItem.user_id == user_id,
                ContentItem.deleted_at.is_(None),
            )
        )
    ).first()
    if item is None:
        raise ContentError("not_found", "Content item not found")
    return item


ALLOWED_PATCH_FIELDS = {
    "title",
    "notes",
    "why_saved",
    "due_at",
    "scheduled_for",
    "priority",
    "hook",
    "concept",
    "adaptation",
    "summary",
}


async def update_item(
    db: AsyncSession, item: ContentItem, patch: dict
) -> ContentItem:
    """Whitelisted fields only. Stage changes go through move_stage for the audit trail."""
    for field, value in patch.items():
        if field not in ALLOWED_PATCH_FIELDS:
            raise ContentError("invalid_field", f"Field not updatable: {field}")
        setattr(item, field, value)
    await db.commit()
    await db.refresh(item)
    return item


async def move_stage(
    db: AsyncSession,
    item: ContentItem,
    to_stage: ContentStage,
    *,
    changed_by: str = "owner",
    reason: str | None = None,
) -> ContentItem:
    if item.stage == to_stage:
        return item
    event = ContentStageEvent(
        content_item_id=item.id,
        from_stage=item.stage,
        to_stage=to_stage,
        changed_by=changed_by,
        reason=reason,
    )
    item.stage = to_stage
    if to_stage is ContentStage.archived:
        item.archived_at = datetime.now(UTC)
    db.add(event)
    await db.commit()
    await db.refresh(item)
    return item


async def soft_delete(db: AsyncSession, item: ContentItem) -> None:
    item.deleted_at = datetime.now(UTC)
    await db.commit()


async def restore(db: AsyncSession, user_id: uuid.UUID, item_id: uuid.UUID) -> ContentItem:
    item = (
        await db.scalars(
            select(ContentItem).where(ContentItem.id == item_id, ContentItem.user_id == user_id)
        )
    ).first()
    if item is None:
        raise ContentError("not_found", "Content item not found")
    item.deleted_at = None
    await db.commit()
    await db.refresh(item)
    return item


async def stage_counts(db: AsyncSession, user_id: uuid.UUID) -> dict[str, int]:
    rows = (
        await db.execute(
            select(ContentItem.stage, func.count())
            .where(ContentItem.user_id == user_id, ContentItem.deleted_at.is_(None))
            .group_by(ContentItem.stage)
        )
    ).all()
    counts = {stage.value: 0 for stage in ContentStage}
    for stage, count in rows:
        key = stage.value if isinstance(stage, ContentStage) else str(stage)
        counts[key] = int(count)
    return counts
