"""URL parsing tests. These guard dedupe, so they matter more than they look."""

import pytest

from app.models.content import Platform, SourceKind
from app.services.urls import (
    UnsupportedUrl,
    extract_urls,
    looks_like_url,
    parse_url,
)


def test_instagram_reel_with_tracking_normalises() -> None:
    parsed = parse_url(
        "https://www.instagram.com/reel/DgZt5KqJM1T/?utm_source=ig_web_copy_link&bqrl=MzRl&avpt=MzRl"
    )
    assert parsed.platform is Platform.instagram
    assert parsed.media_id == "DgZt5KqJM1T"
    assert parsed.normalized == "https://www.instagram.com/reel/DgZt5KqJM1T/"


def test_same_reel_different_urls_collide() -> None:
    a = parse_url("https://www.instagram.com/reel/DgZt5KqJM1T/")
    b = parse_url("http://instagram.com/reels/DgZt5KqJM1T?igsh=abc")
    c = parse_url("instagram.com/reel/DgZt5KqJM1T")
    assert a.normalized == b.normalized == c.normalized


def test_instagram_post_vs_reel_kind() -> None:
    assert parse_url("https://www.instagram.com/p/ABC123/").kind is SourceKind.post
    assert parse_url("https://www.instagram.com/reel/ABC123/").kind is SourceKind.reel


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ?si=track",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ&feature=share",
    ],
)
def test_youtube_variants_share_one_id(url: str) -> None:
    parsed = parse_url(url)
    assert parsed.platform is Platform.youtube
    assert parsed.media_id == "dQw4w9WgXcQ"


def test_youtube_short_kind() -> None:
    parsed = parse_url("https://www.youtube.com/shorts/abc123")
    assert parsed.kind is SourceKind.short


def test_twitter_and_x_share_identity() -> None:
    a = parse_url("https://twitter.com/user/status/123456789")
    b = parse_url("https://x.com/other/status/123456789")
    assert a.platform is Platform.twitter
    assert a.normalized == b.normalized


def test_tiktok_detected() -> None:
    parsed = parse_url("https://www.tiktok.com/@user/video/7312345678901234567")
    assert parsed.platform is Platform.tiktok
    assert parsed.media_id == "7312345678901234567"


def test_unknown_host_still_parses_as_other() -> None:
    parsed = parse_url("https://example.com/article?utm_source=x&id=7")
    assert parsed.platform is Platform.other
    assert "utm_source" not in parsed.normalized
    assert "id=7" in parsed.normalized


def test_empty_url_rejected() -> None:
    with pytest.raises(UnsupportedUrl):
        parse_url("   ")


def test_extract_urls_from_message() -> None:
    text = (
        "loved this https://www.instagram.com/reel/DgZt5KqJM1T/ and "
        "this https://youtu.be/abc123, upload tomorrow"
    )
    urls = extract_urls(text)
    assert len(urls) == 2
    assert urls[0].startswith("https://www.instagram.com/reel/")


def test_extract_urls_dedupes() -> None:
    text = "https://youtu.be/abc123 https://youtu.be/abc123"
    assert len(extract_urls(text)) == 1


def test_extract_urls_handles_missing_scheme() -> None:
    assert extract_urls("check instagram.com/reel/XYZ/ later") == ["instagram.com/reel/XYZ/"]


def test_looks_like_url() -> None:
    assert looks_like_url("https://x.com/a/status/1")
    assert looks_like_url("instagram.com/reel/abc")
    assert not looks_like_url("I shot this one")
