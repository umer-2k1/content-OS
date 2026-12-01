"""URL normalisation and platform detection.

Dedupe depends on this being stable: two links to the same reel must normalise to the
same string, and a link with tracking garbage must still match.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.models.content import Platform, SourceKind

# query parameters that never affect identity
TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "igsh",
    "igshid",
    "bqrl",
    "avpt",
    "share_id",
    "si",
    "feature",
}

INSTAGRAM_PATTERNS = (
    re.compile(r"instagram\.com/(?:reel|reels|p|tv)/([A-Za-z0-9_-]+)"),
)
YOUTUBE_PATTERNS = (
    re.compile(r"youtube\.com/shorts/([A-Za-z0-9_-]+)"),
    re.compile(r"youtube\.com/watch\?(?:.*&)?v=([A-Za-z0-9_-]+)"),
    re.compile(r"youtu\.be/([A-Za-z0-9_-]+)"),
)
TWITTER_PATTERNS = (
    re.compile(r"(?:twitter|x)\.com/[^/]+/status/(\d+)"),
)
TIKTOK_PATTERNS = (
    re.compile(r"tiktok\.com/@[^/]+/video/(\d+)"),
    re.compile(r"tiktok\.com/t/([A-Za-z0-9]+)"),
)


@dataclass(frozen=True)
class ParsedUrl:
    url: str
    normalized: str
    platform: Platform
    kind: SourceKind
    media_id: str | None


class UnsupportedUrl(ValueError):
    """Raised when a string is not a link we can capture."""


def _strip_tracking(query: str) -> str:
    pairs = parse_qsl(query, keep_blank_values=False)
    kept = [(k, v) for k, v in pairs if k.lower() not in TRACKING_PARAMS]
    return urlencode(kept)


def parse_url(raw: str) -> ParsedUrl:
    """Detects platform and media id, and produces a stable comparison key."""
    candidate = raw.strip()
    if not candidate:
        raise UnsupportedUrl("empty url")
    if not candidate.startswith(("http://", "https://")):
        candidate = "https://" + candidate

    parsed = urlparse(candidate)
    host = parsed.netloc.lower().removeprefix("www.").removeprefix("m.")
    if not host:
        raise UnsupportedUrl("no host")

    media_id: str | None = None
    platform = Platform.other
    kind = SourceKind.other

    if "instagram.com" in host:
        platform = Platform.instagram
        kind = SourceKind.reel
        for pattern in INSTAGRAM_PATTERNS:
            match = pattern.search(candidate)
            if match:
                media_id = match.group(1)
                kind = SourceKind.post if "/p/" in candidate else SourceKind.reel
                break
    elif "youtube.com" in host or "youtu.be" in host:
        platform = Platform.youtube
        kind = SourceKind.video
        for pattern in YOUTUBE_PATTERNS:
            match = pattern.search(candidate)
            if match:
                media_id = match.group(1)
                kind = SourceKind.short if "/shorts/" in candidate else SourceKind.video
                break
    elif "twitter.com" in host or host == "x.com":
        platform = Platform.twitter
        kind = SourceKind.thread
        for pattern in TWITTER_PATTERNS:
            match = pattern.search(candidate)
            if match:
                media_id = match.group(1)
                break
    elif "tiktok.com" in host:
        platform = Platform.tiktok
        kind = SourceKind.short
        for pattern in TIKTOK_PATTERNS:
            match = pattern.search(candidate)
            if match:
                media_id = match.group(1)
                break

    # a media id gives an unambiguous canonical form
    if media_id:
        if platform is Platform.instagram:
            normalized = f"https://www.instagram.com/reel/{media_id}/"
        elif platform is Platform.youtube:
            normalized = f"https://www.youtube.com/watch?v={media_id}"
        elif platform is Platform.twitter:
            normalized = f"https://x.com/i/status/{media_id}"
        elif platform is Platform.tiktok:
            normalized = f"https://www.tiktok.com/video/{media_id}"
        else:
            normalized = candidate
    else:
        normalized = urlunparse(
            (
                parsed.scheme or "https",
                host,
                parsed.path.rstrip("/") or "/",
                "",
                _strip_tracking(parsed.query),
                "",
            )
        )

    return ParsedUrl(url=candidate, normalized=normalized, platform=platform, kind=kind, media_id=media_id)


def looks_like_url(text: str) -> bool:
    return bool(
        re.search(r"https?://", text)
        or re.search(r"(instagram\.com|youtube\.com|youtu\.be|x\.com|twitter\.com|tiktok\.com)/", text)
    )


def extract_urls(text: str) -> list[str]:
    """Pulls every candidate link out of a message, order preserved, deduped."""
    found = re.findall(r"https?://[^\s]+", text)
    if not found:
        found = re.findall(
            r"(?:www\.)?(?:instagram\.com|youtube\.com|youtu\.be|x\.com|twitter\.com|tiktok\.com)/[^\s]+",
            text,
        )
    seen: set[str] = set()
    unique: list[str] = []
    for url in (u.rstrip(").,;\"'") for u in found):
        if url not in seen:
            seen.add(url)
            unique.append(url)
    return unique
