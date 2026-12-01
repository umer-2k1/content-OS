"""Daily digest: what is due, what is overdue, what has stalled.

One message per day, not one per card. A notification you dread is a notification you
mute, so this stays short and only fires when there is something to say.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.integrations.telegram import client as telegram
from app.models.content import ContentItem, ContentStage
from app.models.job import JobKind, ProcessingJob
from app.models.user import User

log = get_logger(__name__)

STALE_DAYS = 7


async def run_reminder(db: AsyncSession, job: ProcessingJob) -> None:
    user = (await db.scalars(select(User).limit(1))).first()
    if user is None:
        return

    text = await build_digest(db, user)
    if text is None:
        log.info("reminder.nothing_to_say")
        return

    for chat_id in settings.allowed_chat_ids:
        try:
            await telegram.send_message(chat_id, text)
        except telegram.TelegramError as exc:
            log.warning("reminder.send_failed", chat_id=chat_id, error=str(exc)[:200])


async def build_digest(db: AsyncSession, user: User) -> str | None:
    """Returns HTML text, or None when there is nothing worth interrupting for."""
    tz = ZoneInfo(user.timezone)
    now = datetime.now(tz)
    day_start = datetime.combine(now.date(), time.min, tzinfo=tz)
    day_end = datetime.combine(now.date(), time.max, tzinfo=tz)

    rows = (
        await db.scalars(
            select(ContentItem).where(
                ContentItem.user_id == user.id,
                ContentItem.deleted_at.is_(None),
                ContentItem.stage != ContentStage.archived,
            )
        )
    ).all()

    def local(value: datetime | None) -> datetime | None:
        return value.astimezone(tz) if value else None

    due_today = [
        item
        for item in rows
        if item.due_at and day_start <= local(item.due_at) <= day_end
    ]
    overdue = [
        item
        for item in rows
        if item.due_at and local(item.due_at) < day_start
    ]
    stale = [
        item
        for item in rows
        if item.stage in {ContentStage.recorded, ContentStage.editing}
        and item.updated_at
        and (datetime.now(UTC) - item.updated_at).days >= STALE_DAYS
    ]

    if not (due_today or overdue or stale):
        return None

    lines = [f"☀️ <b>Content OS</b> · {now.strftime('%a %-d %b')}"]

    if due_today:
        lines.append("")
        lines.append(f"<b>Due today</b> ({len(due_today)})")
        for item in due_today[:5]:
            lines.append(f"• {telegram_escape(item.title)} · {item.stage.value}")

    if overdue:
        lines.append("")
        lines.append(f"<b>Overdue</b> ({len(overdue)})")
        for item in sorted(overdue, key=lambda row: row.due_at or now)[:5]:
            when = local(item.due_at)
            lines.append(f"• {telegram_escape(item.title)} · {when.strftime('%-d %b')}")

    if stale:
        lines.append("")
        lines.append(f"<b>Stalled {STALE_DAYS}+ days</b> ({len(stale)})")
        for item in stale[:4]:
            lines.append(f"• {telegram_escape(item.title)} · {item.stage.value}")

    return "\n".join(lines)


def telegram_escape(value: str) -> str:
    from html import escape

    return escape(value[:80], quote=False)


async def maybe_enqueue_digest(db: AsyncSession, *, hour: int = 9) -> bool:
    """Called by the worker loop. At most one digest per day, after the chosen hour."""
    user = (await db.scalars(select(User).limit(1))).first()
    if user is None:
        return False

    tz = ZoneInfo(user.timezone)
    now = datetime.now(tz)
    if now.hour < hour:
        return False

    day_start_local = datetime.combine(now.date(), time.min, tzinfo=tz)
    day_start_utc = day_start_local.astimezone(UTC)

    existing = (
        await db.scalars(
            select(ProcessingJob).where(
                ProcessingJob.kind == JobKind.reminder,
                ProcessingJob.created_at >= day_start_utc,
            )
        )
    ).first()
    if existing is not None:
        return False

    from app.services import jobs as job_service

    await job_service.enqueue(
        db,
        kind=JobKind.reminder,
        user_id=user.id,
        entity_type="digest",
        payload={"window": now.date().isoformat()},
        max_attempts=2,
    )
    log.info("reminder.enqueued", date=now.date().isoformat())
    return True


def next_digest_window(hour: int = 9) -> timedelta:
    """How long until the next digest could fire. Used by the worker to idle cheaply."""
    now = datetime.now(UTC)
    target = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target - now
