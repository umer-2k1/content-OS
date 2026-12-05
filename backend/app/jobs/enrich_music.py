"""Music enrichment: turn a link and a name into a usable track row.

Kept deliberately small. If the model cannot identify the track, the row keeps what the
owner typed — a half-filled track is still useful, an empty one is not.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import AIUnavailable, complete, parse_json
from app.core.logging import get_logger
from app.models.job import ProcessingJob
from app.models.music import MusicTrack
from app.services.ai_models import capture_model_for
from app.services.music_taxonomy import PROMPT_HINT, normalise

log = get_logger(__name__)

PROMPT = """Identify this music track for a content creator's reusable library.

Known information:
- Title: {title}
- Artist: {artist}
- Link: {url}

Return JSON with exactly these keys:
{{
  "title": "track title",
  "artist": "artist name",
  "genre": "one category. {categories}",
  "mood": "one or two words, e.g. cinematic, lo-fi, energetic",
  "usage_notes": "one sentence on where this works in a video"
}}"""


async def run_music_enrich(db: AsyncSession, job: ProcessingJob) -> None:
    if job.entity_id is None:
        raise ValueError("music job without an entity id")

    track = await db.get(MusicTrack, job.entity_id)
    if track is None:
        return

    model = await capture_model_for(db, track.user_id)
    prompt = PROMPT.format(
        title=track.title,
        artist=track.artist or "unknown",
        url=track.source_url or "none",
        categories=PROMPT_HINT,
    )

    try:
        result = await complete(prompt=prompt, model=model, json_mode=True, temperature=0.2)
    except AIUnavailable as exc:
        track.ai_state = "failed"
        await db.commit()
        log.warning("music.enrich_unavailable", error=str(exc)[:200])
        return

    payload = parse_json(result.content)
    if not payload:
        track.ai_state = "failed"
        await db.commit()
        return

    if payload.get("title"):
        track.title = str(payload["title"])[:200]
    if payload.get("artist"):
        track.artist = str(payload["artist"])[:200]
    if payload.get("genre"):
        track.genre = normalise(str(payload["genre"])) or str(payload["genre"])[:80]
    if payload.get("mood"):
        track.mood = str(payload["mood"])[:80]
    if payload.get("usage_notes") and not track.usage_notes:
        track.usage_notes = str(payload["usage_notes"])[:500]

    track.ai_meta = {"model": result.model, "provider": result.provider}
    track.ai_state = "done"
    await db.commit()
    log.info("music.enriched", track_id=str(track.id), model=result.model)
