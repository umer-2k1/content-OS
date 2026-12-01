"""Enrichment parsing tests. No network: the payload is what a model would return."""

from app.ai.client import parse_json
from app.ai.enrich import normalise


def test_normalise_keeps_good_payload() -> None:
    result = normalise(
        {
            "title": "DeepSeek agent plugin system",
            "summary": "An agent where every capability is a plugin.",
            "hook": "DeepSeek just made an agent",
            "concept": "Pluggable agent harness",
            "adaptation": "Rebuild with your own tools",
            "content_type": "demo",
            "tags": ["ai", "agents", "deepseek"],
            "why_saved": "Good 60 second explainer structure",
        },
        model="m",
        provider="openrouter",
    )
    assert result.title == "DeepSeek agent plugin system"
    assert result.content_type == "demo"
    assert result.tags == ["ai", "agents", "deepseek"]


def test_unknown_content_type_falls_back() -> None:
    assert normalise({"content_type": "interpretive-dance"}).content_type == "other"


def test_tags_are_lowercased_deduped_and_clipped() -> None:
    result = normalise({"tags": ["AI", "ai", "  Agents  ", "x", "y", "z", "extra"]})
    assert result.tags == ["ai", "agents", "x", "y", "z"]


def test_long_fields_are_clipped() -> None:
    result = normalise({"summary": "word " * 500, "title": "t" * 500})
    assert result.summary is not None and len(result.summary) <= 400
    assert result.title is not None and len(result.title) <= 120


def test_wrong_types_are_ignored() -> None:
    result = normalise({"title": 42, "summary": ["a"], "tags": "not-a-list"})
    assert result.title is None
    assert result.summary is None
    assert result.tags == []


def test_empty_strings_become_none() -> None:
    assert normalise({"title": "   "}).title is None


def test_parse_json_plain() -> None:
    assert parse_json('{"a": 1}') == {"a": 1}


def test_parse_json_fenced() -> None:
    assert parse_json('```json\n{"a": 2}\n```') == {"a": 2}


def test_parse_json_with_prose_around_it() -> None:
    assert parse_json('Sure! Here you go: {"a": 3} hope that helps') == {"a": 3}


def test_parse_json_garbage_returns_empty() -> None:
    assert parse_json("no json here") == {}


def test_parse_json_array_is_rejected() -> None:
    """A list is not the shape we asked for; treat it as unusable."""
    assert parse_json("[1, 2, 3]") == {}
