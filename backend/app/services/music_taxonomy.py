"""Music categories.

One list, used by three places: the API (filters), the AI prompt (classification), and the
web UI (chips). Keeping it in one module stops the three drifting apart.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MusicCategory:
    slug: str
    label: str
    description: str
    examples: str


CATEGORIES: tuple[MusicCategory, ...] = (
    MusicCategory(
        slug="instrumental",
        label="Instrumental",
        description="No vocals. Safe under a voiceover.",
        examples="Piano beds, guitar loops, orchestral beds",
    ),
    MusicCategory(
        slug="lo-fi",
        label="Lo-fi",
        description="Soft, warm, low attention. Good for talking-head edits.",
        examples="Vinyl crackle, mellow keys, slow drums",
    ),
    MusicCategory(
        slug="ambient",
        label="Soft ambient",
        description="Slow pads, no beat. Use under narration or long b-roll.",
        examples="Drone pads, texture beds, nature layers",
    ),
    MusicCategory(
        slug="cinematic",
        label="Cinematic",
        description="Builds emotion. Good for story endings and reveals.",
        examples="Strings, risers, trailer hits",
    ),
    MusicCategory(
        slug="electronic",
        label="Electronic",
        description="Synths and drum machines. Modern tech feel.",
        examples="Tech house, synthwave, glitch",
    ),
    MusicCategory(
        slug="energetic",
        label="Energetic",
        description="Fast and loud. Use for hooks, cuts and montages.",
        examples="Dubstep, trap, drum and bass",
    ),
    MusicCategory(
        slug="corporate",
        label="Corporate",
        description="Clean and neutral. Safe for product and tutorial videos.",
        examples="Ukulele, soft claps, motivational builds",
    ),
    MusicCategory(
        slug="hip-hop",
        label="Hip-hop",
        description="Strong beat. Good for punchlines and attitude.",
        examples="Boom bap, trap, drill",
    ),
    MusicCategory(
        slug="acoustic",
        label="Acoustic",
        description="Real instruments, warm tone. Personal and calm.",
        examples="Guitar, piano, strings",
    ),
    MusicCategory(
        slug="upbeat",
        label="Upbeat",
        description="Happy and quick. Good for intros and lists.",
        examples="Pop, funk, disco",
    ),
)

BY_SLUG = {category.slug: category for category in CATEGORIES}
SLUGS = tuple(category.slug for category in CATEGORIES)

PROMPT_HINT = "Pick 1 or 2 categories from this list: " + ", ".join(SLUGS)


def normalise(value: str | None) -> str | None:
    """Maps free text to a known category, or returns None.

    The AI is asked for these slugs, but a model can still answer "lo fi" or "Lo-Fi".
    """
    if not value:
        return None
    # a model may answer "instrumental, upbeat" — take the first usable category
    for part in value.replace("/", ",").split(","):
        slug = _one(part)
        if slug:
            return slug
    return None


def _one(value: str) -> str | None:
    cleaned = value.strip().lower().replace("_", "-").replace(" ", "-")
    aliases = {
        "lofi": "lo-fi",
        "lo": "lo-fi",
        "soft-ambient": "ambient",
        "ambience": "ambient",
        "chill": "lo-fi",
        "beat": "hip-hop",
        "beats": "hip-hop",
        "dubstep": "energetic",
        "trap": "energetic",
        "edm": "electronic",
        "synthwave": "electronic",
        "tech": "corporate",
        "motivational": "corporate",
    }
    if cleaned in BY_SLUG:
        return cleaned
    return aliases.get(cleaned)
