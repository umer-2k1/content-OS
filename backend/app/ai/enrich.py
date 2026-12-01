"""Turn a caption and a thumbnail into usable card metadata.

The model is asked for a small, strictly-shaped object. Everything it returns is
validated and clipped before it touches the database, because a bad free model must
never be able to write a 10k-character summary into a card.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.ai.client import AIUnavailable, complete, parse_json
from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)

CONTENT_TYPES = {
    "listicle",
    "tutorial",
    "story",
    "talking_head",
    "demo",
    "case_study",
    "other",
}

PROMPT_VERSION = "capture-v1"

SYSTEM = """You extract structure from a saved social media post so the owner can find it later.
Be concrete. Never invent facts that are not in the caption. If something is unknown, use an
empty string. Return JSON only."""

PROMPT = """Extract metadata from this saved post.

Post metadata:
- Platform: {platform}
- Creator: {creator}
- Title: {title}
- Caption:
{caption}

Return JSON with exactly these keys:
{{
  "title": "max 8 words, specific, no clickbait, no emoji",
  "summary": "2 sentences, max 240 characters, what the post actually shows",
  "hook": "the opening line or visual hook if present, else empty string",
  "concept": "the core idea in one short sentence",
  "adaptation": "how the owner could adapt this for their own channel, one sentence",
  "content_type": "one of {content_types}",
  "tags": ["3 to 5 lowercase single words"],
  "why_saved": "one short guess at why the owner saved it"
}}"""


@dataclass(frozen=True)
class Enrichment:
    title: str | None = None
    summary: str | None = None
    hook: str | None = None
    concept: str | None = None
    adaptation: str | None = None
    content_type: str = "other"
    tags: list[str] = field(default_factory=list)
    why_saved: str | None = None
    model: str | None = None
    provider: str | None = None
    prompt_version: str = PROMPT_VERSION


def _clip(value: object, limit: int) -> str | None:
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if not text:
        return None
    return text[:limit].strip() or None


def _tags(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    tags: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        tag = " ".join(item.lower().split())[:24].strip("#")
        if tag and tag not in tags:
            tags.append(tag)
    return tags[:5]


def normalise(payload: dict, *, model: str | None = None, provider: str | None = None) -> Enrichment:
    """Clips and validates a model payload. Pure, so it is easy to test."""
    content_type = payload.get("content_type")
    if not isinstance(content_type, str) or content_type not in CONTENT_TYPES:
        content_type = "other"

    return Enrichment(
        title=_clip(payload.get("title"), 120),
        summary=_clip(payload.get("summary"), 400),
        hook=_clip(payload.get("hook"), 200),
        concept=_clip(payload.get("concept"), 200),
        adaptation=_clip(payload.get("adaptation"), 300),
        content_type=content_type,
        tags=_tags(payload.get("tags")),
        why_saved=_clip(payload.get("why_saved"), 200),
        model=model,
        provider=provider,
    )


async def enrich(
    *,
    platform: str,
    creator: str | None,
    title: str | None,
    caption: str | None,
    model: str | None = None,
) -> Enrichment | None:
    """Returns None when AI is unavailable — the card is still saved, just unenriched."""
    if not caption and not title:
        return None

    prompt = PROMPT.format(
        platform=platform,
        creator=creator or "unknown",
        title=title or "unknown",
        caption=(caption or "")[:3000],
        content_types=", ".join(sorted(CONTENT_TYPES)),
    )

    try:
        result = await complete(
            prompt=prompt,
            system=SYSTEM,
            model=model or settings.default_capture_model,
            json_mode=True,
            temperature=0.2,
        )
    except AIUnavailable as exc:
        log.warning("enrich.unavailable", error=str(exc)[:200])
        return None

    payload = parse_json(result.content)
    if not payload:
        log.warning("enrich.unparseable", model=result.model, preview=result.content[:120])
        return None

    return normalise(payload, model=result.model, provider=result.provider)
