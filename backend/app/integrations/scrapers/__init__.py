"""Single extractor entry point.

Instagram, YouTube, X and TikTok all go through yt-dlp, which already maintains the
per-platform quirks. The only platform-specific rule we add is the cookies file:
Instagram returns a login wall to anonymous requests, and that must be a loud,
recognisable failure so the app can ask the owner to refresh the session.
"""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger
from app.integrations.scrapers.base import ScrapedMedia, ScrapeError, to_media

log = get_logger(__name__)

_LOGIN_MARKERS = (
    "login page",
    "login required",
    "rate-limit for accessing posts anonymously",
    "redirected to the login",
    "checkpoint",
)


def _cookie_path() -> Path | None:
    """Returns the cookies file only when it actually exists.

    The value in .env is written relative to the repository root, but the app may be
    started from `backend/`, so both anchors are tried before giving up.
    """
    raw = getattr(settings, "instagram_cookie_file", "") or ""
    if not raw:
        return None

    candidate = Path(raw)
    if candidate.is_absolute():
        return candidate if candidate.exists() else None

    backend_dir = Path(__file__).resolve().parents[3]  # .../backend
    repo_root = backend_dir.parent
    for anchor in (Path.cwd(), backend_dir, repo_root):
        path = anchor / raw
        if path.exists():
            return path

    # Hosted deployments cannot ship the file; it arrives as a base64 secret and is
    # written to a private temp file once per process.
    encoded = getattr(settings, "instagram_cookies_b64", "") or ""
    if encoded:
        target = Path(tempfile.gettempdir()) / "content-os-instagram-cookies.txt"
        if not target.exists():
            try:
                target.write_bytes(base64.b64decode(encoded))
                target.chmod(0o600)
            except Exception as exc:  # a bad secret must not crash the worker
                log.warning("scraper.cookie_decode_failed", error=str(exc)[:120])
                return None
        return target

    return None


def _ydl_options(cookies_path: Path | None = None) -> dict[str, Any]:
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "socket_timeout": settings.scraper_timeout_seconds,
        "noplaylist": True,
        "extract_flat": False,
        "retries": 1,
        # metadata only: a missing downloadable format is not a failure
        "ignore_no_formats_error": True,
    }
    cookies = cookies_path or _cookie_path()
    if cookies is not None:
        options["cookiefile"] = str(cookies)
    return options


def fetch(url: str, *, platform: str | None = None, cookies_path: Path | None = None) -> ScrapedMedia:
    """Blocking fetch. Callers run this in a worker thread, never inside a request."""
    try:
        import yt_dlp  # imported lazily so the API boots without it
    except ImportError as exc:  # pragma: no cover
        raise ScrapeError("yt-dlp is not installed") from exc

    try:
        with yt_dlp.YoutubeDL(_ydl_options(cookies_path)) as ydl:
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
