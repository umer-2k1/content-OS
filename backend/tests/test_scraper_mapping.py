"""Scraper mapping tests. The info dict shape comes from yt-dlp; no network here."""

from datetime import UTC

from app.integrations.scrapers.base import to_media

INSTAGRAM_INFO = {
    "id": "DgZt5KqJM1T",
    "title": "Video by buildarc.ai",
    "description": "DeepSeek just made an AI agent where everything is a plugin 🐋\n\nModel writes the plan",
    "uploader": "BuildArc",
    "uploader_id": "40947828193",
    "duration": 60.308998107910156,
    "thumbnail": "https://cdn.example.com/thumb.jpg",
    "timestamp": 1796119306,
    "extractor": "instagram",
    "webpage_url": "https://www.instagram.com/reel/DgZt5KqJM1T/",
}


def test_maps_instagram_reel() -> None:
    media = to_media(INSTAGRAM_INFO)
    assert media.media_id == "DgZt5KqJM1T"
    assert media.creator == "BuildArc"
    assert media.creator_handle == "40947828193"
    assert media.duration_seconds == 60
    assert media.thumbnail_url == "https://cdn.example.com/thumb.jpg"
    assert media.posted_at is not None
    assert media.posted_at.tzinfo == UTC


def test_caption_keeps_newlines() -> None:
    media = to_media(INSTAGRAM_INFO)
    assert media.caption is not None
    assert "\n" in media.caption


def test_missing_fields_do_not_raise() -> None:
    media = to_media({"id": "x"})
    assert media.media_id == "x"
    assert media.title is None
    assert media.duration_seconds is None
    assert media.posted_at is None


def test_title_falls_back_to_first_line_of_caption() -> None:
    media = to_media({"description": "First line hook\nsecond line"})
    assert media.title == "First line hook"


def test_long_title_is_truncated() -> None:
    media = to_media({"title": "x" * 800})
    assert media.title is not None
    assert len(media.title) <= 300


def test_whitespace_in_titles_is_collapsed() -> None:
    media = to_media({"title": "  hello\n\n   world  "})
    assert media.title == "hello world"


def test_boolean_duration_is_ignored() -> None:
    """yt-dlp occasionally yields odd types; a bool is not a duration."""
    media = to_media({"duration": True})
    assert media.duration_seconds is None


def test_raw_keeps_only_useful_keys() -> None:
    media = to_media(INSTAGRAM_INFO)
    assert set(media.raw) <= {"id", "title", "uploader", "duration", "webpage_url", "extractor"}
    assert media.raw["extractor"] == "instagram"


def test_handle_from_uploader_url() -> None:
    media = to_media({"uploader_url": "https://www.instagram.com/buildarc.ai/"})
    assert media.creator_handle == "buildarc.ai"
