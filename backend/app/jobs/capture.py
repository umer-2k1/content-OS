"""The capture task: scrape, store the thumbnail, enrich with AI, apply.

Every step degrades: a scrape failure keeps the link, an AI failure keeps the card.
The card is never deleted because an upstream provider misbehaved.
"""

from __future__ import annotations

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.enrich import enrich
from app.core.logging import get_logger
from app.integrations.scrapers import ScrapeError, fetch
from app.integrations.storage import cloudinary
from app.models.content import ContentItem, ProcessingState
from app.models.job import ProcessingJob
from app.services.ai_models import capture_model_for
from app.services.secrets_store import instagram_cookies_path

log = get_logger(__name__)


async def run_capture(db: AsyncSession, job: ProcessingJob) -> None:
    if job.entity_id is None:
        raise ValueError("capture job without an entity id")

    item = await db.get(ContentItem, job.entity_id)
    if item is None:
        log.warning("capture.missing_item", item_id=str(job.entity_id))
        return

    item.processing = ProcessingState.running
    await db.commit()

    # 1. metadata. Blocking extractor runs off the event loop.
    cookies = await instagram_cookies_path(db)
    try:
        media = await asyncio.to_thread(
            fetch, item.source_url, platform=item.source_platform.value, cookies_path=cookies
        )
    except ScrapeError as exc:
        item.processing = ProcessingState.failed
        item.processing_error = (
            "Instagram session expired" if exc.login_required else exc.message[:500]
        )
        await db.commit()
        log.warning("capture.scrape_failed", item_id=str(item.id), error=exc.message[:200])
        return
    except Exception as exc:  # unexpected extractor bug must not kill the worker
        item.processing = ProcessingState.failed
        item.processing_error = str(exc)[:500]
        await db.commit()
        return

    if media.title and item.title in {"Untitled reference", "Untitled Instagram reel"}:
        item.title = media.title
    if media.caption:
        item.caption = media.caption
    if media.creator:
        item.creator_name = media.creator
    if media.duration_seconds:
        item.duration_seconds = media.duration_seconds
    if media.posted_at:
        item.posted_at = media.posted_at
    if media.media_id and not item.source_media_id:
        item.source_media_id = media.media_id
    item.scraper_raw = media.raw or {}

    # 2. thumbnail. Best effort: a missing thumbnail never blocks the card.
    if media.thumbnail_url:
        try:
            stored = await cloudinary.upload_from_url(media.thumbnail_url, folder=_folder(item))
            item.thumbnail_url = stored.url
            item.thumbnail_key = stored.public_id
        except Exception as exc:
            log.warning("capture.thumbnail_failed", item_id=str(item.id), error=str(exc)[:200])
            item.thumbnail_url = media.thumbnail_url  # keep the remote URL as a fallback

    await db.commit()

    # 3. AI enrichment.
    model = await capture_model_for(db, item.user_id)
    enrichment = await enrich(
        platform=item.source_platform.value,
        creator=item.creator_name,
        title=item.title,
        caption=item.caption,
        model=model,
    )

    if enrichment is None:
        item.processing = ProcessingState.failed
        item.processing_error = "AI enrichment unavailable"
        await db.commit()
        return

    if enrichment.title:
        item.title = enrichment.title
    item.summary = enrichment.summary
    item.hook = enrichment.hook
    item.concept = enrichment.concept
    item.adaptation = enrichment.adaptation
    if enrichment.why_saved and not item.why_saved:
        item.why_saved = enrichment.why_saved
    item.ai_meta = {
        "content_type": enrichment.content_type,
        "tags": enrichment.tags,
        "model": enrichment.model,
        "provider": enrichment.provider,
        "prompt_version": enrichment.prompt_version,
    }
    item.processing = ProcessingState.done
    item.processing_error = None
    await db.commit()

    log.info(
        "capture.done",
        item_id=str(item.id),
        model=enrichment.model,
        tags=len(enrichment.tags),
    )


def _folder(item: ContentItem) -> str:
    return f"content-os/{item.user_id}/{item.id}"
