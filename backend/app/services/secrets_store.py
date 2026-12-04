"""Resolves runtime secrets that cannot live in environment variables."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.app_config import AppConfig

log = get_logger(__name__)

COOKIE_KEY = "instagram_cookies"
_cache: Path | None = None


def _write(encoded: str) -> Path | None:
    target = Path(tempfile.gettempdir()) / "content-os-instagram-cookies.txt"
    try:
        target.write_bytes(base64.b64decode(encoded))
        target.chmod(0o600)
    except Exception as exc:
        log.warning("secrets.cookie_decode_failed", error=str(exc)[:120])
        return None
    return target


async def instagram_cookies_path(db: AsyncSession) -> Path | None:
    """File on disk wins, then the base64 env secret, then the database row."""
    global _cache
    if _cache and _cache.exists():
        return _cache

    raw = (settings.instagram_cookie_file or "").strip()
    if raw:
        for anchor in (Path.cwd(), Path(__file__).resolve().parents[2], Path(__file__).resolve().parents[3]):
            candidate = anchor / raw
            if candidate.exists():
                _cache = candidate
                return candidate

    if settings.instagram_cookies_b64:
        _cache = _write(settings.instagram_cookies_b64)
        return _cache

    row = await db.get(AppConfig, COOKIE_KEY)
    if row is not None and row.value:
        _cache = _write(row.value)
        return _cache

    return None


async def save_instagram_cookies(db: AsyncSession, base64_value: str) -> None:
    global _cache
    row = await db.get(AppConfig, COOKIE_KEY)
    if row is None:
        row = AppConfig(key=COOKIE_KEY, value=base64_value)
        db.add(row)
    else:
        row.value = base64_value
    await db.commit()
    _cache = None
