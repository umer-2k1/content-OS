"""Card template tests: escaping, limits and button payloads."""

from datetime import UTC, datetime

import pytest

from app.integrations.telegram.card import (
    MAX_CALLBACK,
    MAX_TEXT,
    CardContent,
    build_card,
    build_duplicate_notice,
)

CARD_ID = "2a1f8f0c-0f1e-4b1a-9d55-1f2c3b4a5e60"


def make_card(**overrides) -> CardContent:
    base = dict(
        id=CARD_ID,
        title="Snowflake Cortex: AI SQL that just works",
        platform="instagram",
        creator="@datawithbaraa",
        duration_seconds=42,
        tags=("ai", "sql", "demo"),
        summary="Screen demo of natural language to SQL. Payoff lands at second 8.",
        stage="idea",
        priority="medium",
        source_url="https://www.instagram.com/reel/DgZt5KqJM1T/",
    )
    base.update(overrides)
    return CardContent(**base)


def test_card_contains_title_creator_and_duration() -> None:
    text, markup = build_card(make_card())
    assert "Snowflake Cortex" in text
    assert "@datawithbaraa" in text
    assert "0:42" in text
    assert markup["inline_keyboard"]


def test_tags_become_hashtags() -> None:
    text, _ = build_card(make_card())
    assert "#ai" in text and "#sql" in text and "#demo" in text


def test_html_is_escaped() -> None:
    """Captions contain <, > and & — an unescaped one breaks the message."""
    text, _ = build_card(make_card(title="A <b>bold</b> idea & more", creator="@a<b>"))
    assert "<b>bold</b>" not in text.replace("<b>", "", 1) or "&lt;b&gt;" in text
    assert "&amp; more" in text
    assert "&lt;b&gt;" in text


def test_title_is_truncated() -> None:
    text, _ = build_card(make_card(title="word " * 200))
    assert len(text) < MAX_TEXT
    assert "…" in text


def test_summary_omitted_when_failed() -> None:
    text, markup = build_card(make_card(processing_failed=True))
    assert "Metadata unavailable" in text
    labels = [button["text"] for row in markup["inline_keyboard"] for button in row]
    assert any("Retry" in label for label in labels)


def test_due_date_uses_owner_timezone() -> None:
    due = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)  # 17:00 Karachi
    text, _ = build_card(make_card(due_at=due), timezone="Asia/Karachi")
    assert "5:00 PM" in text


def test_due_placeholder_when_missing() -> None:
    text, _ = build_card(make_card())
    assert "📅 —" in text


def test_callback_data_fits_telegram_limit() -> None:
    _, markup = build_card(make_card())
    for row in markup["inline_keyboard"]:
        for button in row:
            if "callback_data" in button:
                assert len(button["callback_data"].encode()) <= MAX_CALLBACK


def test_open_button_uses_url_not_callback() -> None:
    """The original link must be a real URL button so Telegram opens it."""
    _, markup = build_card(make_card())
    first = markup["inline_keyboard"][0][0]
    assert first["url"] == "https://www.instagram.com/reel/DgZt5KqJM1T/"


def test_duplicate_card_is_short_and_flagged() -> None:
    text, markup = build_card(make_card(duplicate_of="#127"))
    assert "Already saved" in text
    assert "#127" in text
    assert len(markup["inline_keyboard"]) == 1


def test_duplicate_notice_helper() -> None:
    text, markup = build_duplicate_notice(make_card(), "#127")
    assert "#127" in text
    assert markup["inline_keyboard"][0][0]["text"] == "Open existing"


def test_priority_and_stage_are_labelled() -> None:
    text, _ = build_card(make_card(stage="editing", priority="urgent"))
    assert "Editing" in text
    assert "Urgent" in text


def test_unknown_platform_does_not_crash() -> None:
    text, _ = build_card(make_card(platform="mastodon"))
    assert "link" in text


@pytest.mark.parametrize("stage", ["idea", "recorded", "editing", "ready", "published", "archived"])
def test_every_stage_renders(stage: str) -> None:
    text, _ = build_card(make_card(stage=stage))
    assert stage.capitalize() in text
