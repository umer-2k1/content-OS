"""Single extractor entry point.

Instagram, YouTube, X and TikTok all go through yt-dlp, which already maintains the
per-platform quirks. The only platform-specific rule we add is the cookies file:
Instagram returns a login wall to anonymous requests, and that must be a loud,
recognisable failure so the app can ask the owner to refresh the session.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger
from app.integrations.scrapers.base import ScrapeError, ScrapedMedia, to_media

log = get_logger(__name__)

_LOGIN_MARKERS = (
    "login page",
    "login required",
    "rate-limit for accessing posts anonymously",
    "redirected to the login",
    "checkpoint",
)


def _cookie_path() -> Path | None:
    """Returns the cookies file only when it actually exists."""
    raw = getattr(settings, "instagram_cookie_file", "") or ""
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[3] / raw
    return path if path.exists() else None


def _ydl_options() -> dict[str, Any]:
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "socket_timeout": settings.scraper_timeout_seconds,
        "noplaylist": True,
        "extract_flat": False,
        "retries": 1,
    }
    cookies = _cookie_path()
    if cookies is not None:
        options["cookiefile"] = str(cookies)
    return options


def fetch(url: str, *, platform: str | None = None) -> ScrapedMedia:
    """Blocking fetch. Callers run this in a worker thread, never inside a request."""
    try:
        import yt_dlp  # imported lazily so the API boots without it
    except ImportError as exc:  # pragma: no cover
        raise ScrapeError("yt-dlp is not installed") from exc

    try:
        with yt_dlp.YoutubeDL(_ydl_options()) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        message = str(exc)
        login_required = any(marker in message.lower() for marker in _LOGIN_MARKERS)
        log.warning(
            "scraper.failed",
            url=url,
            platform=platform,
            login_required=login_required,
            error=message[:300],
        )
        raise ScrapeError(message[:500], login_required=login_required) from exc

    if not isinstance(info, dict):
        raise ScrapeError("extractor returned no metadata")

    media = to_media(info)
    log.info(
        "scraper.ok",
        platform=platform,
        media_id=media.media_id,
        has_thumbnail=bool(media.thumbnail_url),
    )
    return media
