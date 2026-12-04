"""Telegram Bot API client. Thin, typed, and never logs the token."""

from __future__ import annotations

import html
import re
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


class TelegramError(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.telegram_bot_token)


def _endpoint(method: str) -> str:
    base = (settings.telegram_api_base or "https://api.telegram.org").rstrip("/")
    return f"{base}/bot{settings.telegram_bot_token}/{method}"


def _client(timeout: float) -> httpx.AsyncClient:
    """Honours an optional proxy so the bot works on networks that block Telegram."""
    proxy = settings.telegram_proxy_url or None
    return httpx.AsyncClient(timeout=timeout, proxy=proxy)


async def call(method: str, payload: dict[str, Any], *, timeout: float = 15) -> dict:
    """Single call wrapper. Raises TelegramError with a safe message on failure."""
    if not is_configured():
        raise TelegramError("Telegram is not configured")

    try:
        async with _client(timeout) as client:
            response = await client.post(_endpoint(method), json=payload)
    except httpx.HTTPError as exc:
        raise TelegramError(f"transport: {exc}") from exc

    data = response.json() if response.content else {}
    if response.status_code >= 400 or not data.get("ok", False):
        description = str(data.get("description", ""))[:200]
        log.warning("telegram.call_failed", method=method, status=response.status_code, description=description)
        raise TelegramError(description or f"HTTP {response.status_code}")
    return data


async def send_message(
    chat_id: int,
    text: str,
    *,
    reply_markup: dict | None = None,
    disable_preview: bool = True,
    reply_to: int | None = None,
) -> dict:
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": disable_preview},
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    if reply_to:
        payload["reply_to_message_id"] = reply_to
    return await call("sendMessage", payload)


async def edit_message(
    chat_id: int,
    message_id: int,
    text: str,
    *,
    reply_markup: dict | None = None,
) -> dict:
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text,
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},
    }
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    return await call("editMessageText", payload)


async def answer_callback(callback_query_id: str, text: str | None = None) -> dict:
    payload: dict[str, Any] = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text[:200]
    return await call("answerCallbackQuery", payload)


async def set_webhook(url: str, secret: str) -> dict:
    return await call(
        "setWebhook",
        {
            "url": url,
            "secret_token": secret,
            "allowed_updates": ["message", "edited_message", "callback_query"],
        },
    )


async def get_me(timeout: float = 6) -> dict:
    """Short timeout on purpose: a blocked network must fail fast, not hang a page."""
    return await call("getMe", {}, timeout=timeout)


_MD_BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)
_MD_ITALIC = re.compile(r"(?<!\*)\*([^*\n]+?)\*(?!\*)")
_MD_CODE = re.compile(r"`([^`\n]+)`")


def format_outgoing(text: str) -> str:
    """Make model output safe for parse_mode=HTML.

    Escape first, then allow the two marks a model reliably produces. Anything else is
    left literal, which is better than a 400 from Telegram.
    """
    escaped = html.escape(text, quote=False)
    escaped = _MD_BOLD.sub(r"<b>\1</b>", escaped)
    escaped = _MD_ITALIC.sub(r"<i>\1</i>", escaped)
    escaped = _MD_CODE.sub(r"<code>\1</code>", escaped)
    return escaped
