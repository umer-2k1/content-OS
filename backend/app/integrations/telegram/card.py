"""Telegram card template.

Telegram gives us: HTML formatting (bold, italic, links, blockquote), emoji as text,
and inline keyboards. It gives us no custom colours, fonts or card chrome — the bubble
belongs to the user's theme. So the template is written for scannability, not decoration.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

# Telegram limits
MAX_TEXT = 4096
MAX_CALLBACK = 64  # bytes

PRIORITY_LABEL = {"low": "Low", "medium": "Medium", "high": "High", "urgent": "Urgent"}
PRIORITY_DOT = {"low": "○", "medium": "●", "high": "▲", "urgent": "🔥"}
STAGE_LABEL = {
    "idea": "Idea",
    "recorded": "Recorded",
    "editing": "Editing",
    "ready": "Ready",
    "published": "Published",
    "archived": "Archived",
}
PLATFORM_ICON = {"instagram": "📸", "youtube": "▶️", "twitter": "𝕏", "tiktok": "🎵"}
PLATFORM_LABEL = {
    "instagram": "IG",
    "youtube": "YT",
    "twitter": "X",
    "tiktok": "TT",
    "other": "web",
}


@dataclass(frozen=True)
class CardContent:
    """Everything the card needs. No ORM objects, so it is trivially testable."""

    id: str
    title: str
    platform: str
    creator: str | None = None
    duration_seconds: int | None = None
    tags: tuple[str, ...] = ()
    summary: str | None = None
    stage: str = "idea"
    priority: str = "medium"
    due_at: datetime | None = None
    source_url: str | None = None
    processing_failed: bool = False
    duplicate_of: str | None = None


def _truncate(text: str, limit: int) -> str:
    """Truncate on a word boundary and mark the cut."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip() + "…"


def _duration(seconds: int | None) -> str | None:
    if not seconds or seconds <= 0:
        return None
    minutes, rest = divmod(seconds, 60)
    return f"{minutes}:{rest:02d}"


def _due(due_at: datetime | None, tz: str) -> str:
    if due_at is None:
        return "—"
    local = due_at.astimezone(ZoneInfo(tz))
    return local.strftime("%a %-d %b, %-I:%M %p")


def build_card(card: CardContent, *, timezone: str = "Asia/Karachi") -> tuple[str, dict]:
    """Returns (html text, inline_keyboard markup)."""

    lines: list[str] = []

    if card.duplicate_of:
        lines.append(f"⚠️ <b>Already saved</b> as {escape(card.duplicate_of)}")
    else:
        lines.append(f"🎬 <b>{escape(_truncate(card.title, 120))}</b>")

    meta = [f"{PLATFORM_ICON.get(card.platform, '🔗')} {PLATFORM_LABEL.get(card.platform, 'link')}"]
    if card.creator:
        meta.append(escape(card.creator))
    duration = _duration(card.duration_seconds)
    if duration:
        meta.append(duration)
    lines.append(" · ".join(meta))

    if card.tags:
        tag_list = " ".join(f"#{escape(tag.replace(' ', '_'))}" for tag in card.tags[:5])
        lines.append(f"🏷 {tag_list}")

    if card.processing_failed:
        lines.append("⚠️ <i>Metadata unavailable — link saved, tap Retry.</i>")
    elif card.summary:
        lines.append("")
        lines.append(escape(_truncate(card.summary, 400)))

    stage = STAGE_LABEL.get(card.stage, card.stage)
    priority = PRIORITY_LABEL.get(card.priority, card.priority)
    dot = PRIORITY_DOT.get(card.priority, "●")
    lines.append("")
    lines.append(f"📌 {escape(stage)} · {dot} {escape(priority)} · 📅 {escape(_due(card.due_at, timezone))}")

    text = _truncate("\n".join(lines), MAX_TEXT)

    rows: list[list[dict]] = []
    if card.duplicate_of:
        rows.append([_button("Open existing", card, "open")])
    else:
        first_row = []
        if card.source_url:
            first_row.append({"text": "▶ Open original", "url": card.source_url})
        first_row.append(_button("🚀 Shot", card, "record"))
        first_row.append(_button("✏️ Edit", card, "edit"))
        rows.append(first_row)

        rows.append(
            [
                _button("📅 Schedule", card, "schedule"),
                _button("⚡ Urgent", card, "urgent"),
                _button("🗑 Archive", card, "archive"),
            ]
        )

        if card.processing_failed:
            rows.append([_button("🔄 Retry", card, "retry")])

    return text, {"inline_keyboard": rows}


def _button(label: str, card: CardContent, action: str) -> dict:
    """callback_data must stay within 64 bytes: short action + uuid."""
    payload = f"a{action[:3]}:{card.id}"
    if len(payload.encode()) > MAX_CALLBACK:
        raise ValueError(f"callback_data too long for {action}")
    return {"text": label, "callback_data": payload}


def build_duplicate_notice(card: CardContent, existing_ref: str) -> tuple[str, dict]:
    """Shorter variant used when a link was already saved."""
    text = (
        f"⚠️ <b>Already saved</b> as {escape(existing_ref)}\n"
        f"🎬 {escape(_truncate(card.title, 100))}"
    )
    return text, {"inline_keyboard": [[_button("Open existing", card, "open")]]}
