"""Render the real Telegram card template to an HTML preview file.

Run:  .venv/bin/python scripts/preview_cards.py
Out:  ../mockups/telegram-cards.html

Why: the template output is plain HTML + inline keyboard, so a local page can show
exactly what Telegram will render. No Telegram API access needed.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.integrations.telegram.card import CardContent, build_card  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "mockups" / "telegram-cards.html"

BASE_URL = "https://www.instagram.com/reel/DgZt5KqJM1T/"
NOW = datetime.now(UTC)

SAMPLES: list[tuple[str, CardContent]] = [
    (
        "Fresh capture · idea · medium",
        CardContent(
            id="a1b2c3d4-0001-4111-8111-111111111111",
            title="Snowflake Cortex: AI SQL that just works",
            platform="instagram",
            creator="@datawithbaraa",
            duration_seconds=42,
            tags=("ai", "sql", "demo"),
            summary="Screen demo of natural language to SQL. Payoff lands at second 8, not before.",
            stage="idea",
            priority="medium",
            source_url=BASE_URL,
        ),
    ),
    (
        "Urgent · due today",
        CardContent(
            id="a1b2c3d4-0002-4111-8111-222222222222",
            title="DeepSeek made an agent where everything is a plugin",
            platform="instagram",
            creator="@buildarc.ai",
            duration_seconds=60,
            tags=("ai", "agents", "deepseek"),
            summary="Model writes the plan, harness gives it tools. Strong 60s explainer structure.",
            stage="idea",
            priority="urgent",
            due_at=NOW + timedelta(days=1),
            source_url=BASE_URL,
        ),
    ),
    (
        "Editing · high · scheduled",
        CardContent(
            id="a1b2c3d4-0003-4111-8111-333333333333",
            title="3 hooks that doubled my retention",
            platform="youtube",
            creator="@hooklab",
            duration_seconds=725,
            tags=("hooks", "retention"),
            summary="Every reel is a hook teardown. Best one to study before a shoot.",
            stage="editing",
            priority="high",
            due_at=NOW + timedelta(days=3),
            source_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        ),
    ),
    (
        "Scrape failed · link kept · retry offered",
        CardContent(
            id="a1b2c3d4-0004-4111-8111-444444444444",
            title="Untitled Instagram reel",
            platform="instagram",
            stage="idea",
            priority="medium",
            processing_failed=True,
            source_url=BASE_URL,
        ),
    ),
    (
        "Duplicate detected",
        CardContent(
            id="a1b2c3d4-0001-4111-8111-111111111111",
            title="Snowflake Cortex: AI SQL that just works",
            platform="instagram",
            creator="@datawithbaraa",
            duplicate_of="#127",
        ),
    ),
    (
        "Long caption · truncation",
        CardContent(
            id="a1b2c3d4-0005-4111-8111-555555555555",
            title="A very long title that keeps going far past any sensible length because the caption began with a sentence and never stopped " * 2,
            platform="twitter",
            creator="@levelsio",
            tags=("pricing", "teardown", "saas", "growth", "thread"),
            summary="A pricing page teardown. " * 60,
            stage="published",
            priority="low",
            source_url="https://x.com/levelsio",
        ),
    ),
]

TIMESTAMP = NOW.strftime("%H:%M")


def render_message(index: int, label: str, text: str, markup: dict) -> str:
    """Telegram HTML is a subset of HTML, so the text renders as-is inside a bubble."""
    keyboard = ""
    rows = markup.get("inline_keyboard", [])
    if rows:
        buttons = []
        for row in rows:
            for button in row:
                kind = "url" if "url" in button else "cb"
                payload = button.get("url") or button.get("callback_data", "")
                buttons.append(
                    f'<span class="btn {kind}" title="{escape(payload)}">'
                    f"{escape(button['text'])}</span>"
                )
        keyboard = f'<div class="kb">{"".join(buttons)}</div>'

    return f"""
    <div class="sample">
      <div class="label"><span class="num">{index}</span>{escape(label)}</div>
      <div class="bubble bot">
        <div class="msg">{text}</div>
        <div class="time">{TIMESTAMP}</div>
        {keyboard}
      </div>
    </div>"""


def main() -> None:
    samples_html = "".join(
        render_message(i + 1, label, *build_card(card, timezone="Asia/Karachi"))
        for i, (label, card) in enumerate(SAMPLES)
    )

    page = f"""<!doctype html>
<html lang="en" class="dark">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Telegram card previews</title>
<style>
  :root {{
    --bg:#0e1621; --bubble:#182533; --bubble-2:#212d3b; --text:#e9eef3;
    --muted:#7d8b99; --link:#64b5f6; --btn:#1f2f3f; --line:#22303f; --accent:#7c5cff;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:#07090c; color:var(--text);
         font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; }}
  header {{ padding:18px 20px 12px; border-bottom:1px solid var(--line); }}
  h1 {{ margin:0 0 4px; font-size:15px; font-weight:600; }}
  header p {{ margin:0; font-size:12px; color:var(--muted); }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(330px,1fr));
           gap:18px; padding:18px 20px 60px; align-items:start; }}
  .sample {{ display:flex; flex-direction:column; gap:8px; }}
  .label {{ font-size:11px; color:var(--muted); text-transform:uppercase;
            letter-spacing:.04em; display:flex; align-items:center; gap:6px; }}
  .num {{ display:inline-grid; place-items:center; width:16px; height:16px;
          border-radius:4px; background:#1b2530; color:#9fb0c0; font-size:10px; }}
  .bubble {{ background:var(--bubble); border-radius:12px 12px 12px 4px; padding:8px 10px 6px;
             max-width:340px; position:relative; box-shadow:0 1px 2px #0006; }}
  .msg {{ font-size:13px; line-height:1.45; white-space:pre-wrap; word-wrap:break-word; }}
  .msg b {{ font-weight:600; }}
  .msg i {{ color:#c8d4e0; }}
  .time {{ text-align:right; font-size:10px; color:var(--muted); margin-top:2px; }}
  .kb {{ display:flex; flex-wrap:wrap; gap:4px; margin-top:6px;
         border-top:1px solid var(--line); padding-top:6px; }}
  .btn {{ flex:1 1 auto; min-width:84px; text-align:center; font-size:11.5px; padding:5px 8px;
          border-radius:7px; background:var(--btn); color:var(--link); }}
  .btn.url {{ color:#8ab4f8; }}
  .note {{ padding:0 20px 24px; font-size:11.5px; color:var(--muted); max-width:760px; }}
  code {{ background:#141c25; padding:1px 4px; border-radius:4px; font-size:11px; }}
</style>
</head>
<body>
<header>
  <h1>Telegram card template · live output</h1>
  <p>Generated from the real backend template (<code>app/integrations/telegram/card.py</code>), not hand-written.</p>
</header>
<div class="grid">{samples_html}</div>
<div class="note">
  Rendering notes: Telegram shows plain bubbles in the user's own theme, so colours here only
  approximate a dark client. Bold, italic, hashtags, line breaks and inline keyboard buttons are
  real. Buttons with a URL open the original post; the rest send a callback action.
</div>
</body>
</html>
"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} ({len(page)} chars, {len(SAMPLES)} samples)")


if __name__ == "__main__":
    main()
