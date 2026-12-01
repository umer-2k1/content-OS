"""Shared scraper types. Mapping is pure so it can be tested without a network call."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True)
class ScrapedMedia:
    """Normalised metadata. Provider-specific payloads stay in `raw`."""

    media_id: str | None
    title: str | None
    caption: str | None
    creator: str | None
    creator_handle: str | None
    thumbnail_url: str | None
    duration_seconds: int | None
    posted_at: datetime | None
    view_count: int | None
    like_count: int | None
    raw: dict = field(default_factory=dict)


class ScrapeError(Exception):
    """Any provider failure. Callers treat this as retryable, never fatal."""

    def __init__(self, message: str, *, login_required: bool = False):
        super().__init__(message)
        self.message = message
        self.login_required = login_required


def to_media(info: dict) -> ScrapedMedia:
    """Maps a yt-dlp info dict to our shape.

    yt-dlp is the extractor for every platform we support, so this one function keeps
    platform quirks out of the rest of the app.
    """
    timestamp = info.get("timestamp")
    posted_at = (
        datetime.fromtimestamp(int(timestamp), tz=UTC) if isinstance(timestamp, (int, float)) else None
    )

    description = info.get("description") or ""
    title = info.get("title") or _first_line(description) or None

    return ScrapedMedia(
        media_id=str(info["id"]) if info.get("id") else None,
        title=_clean(title),
        caption=description.strip() or None,
        creator=_clean(info.get("uploader") or info.get("channel")),
        creator_handle=_handle(info),
        thumbnail_url=info.get("thumbnail"),
        duration_seconds=_int(info.get("duration")),
        posted_at=posted_at,
        view_count=_int(info.get("view_count")),
        like_count=_int(info.get("like_count")),
        raw={k: info.get(k) for k in ("id", "title", "uploader", "duration", "webpage_url", "extractor")},
    )


def _int(value: object) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    return None


def _clean(value: str | None) -> str | None:
    if not value:
        return None
    return " ".join(value.split())[:300]


def _first_line(text: str) -> str | None:
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:120]
    return None


def _handle(info: dict) -> str | None:
    for key in ("uploader_id", "channel_id", "uploader_url", "channel_url"):
        value = info.get(key)
        if not value:
            continue
        text = str(value).rstrip("/")
        return text.rsplit("/", 1)[-1].lstrip("@")
    return None
