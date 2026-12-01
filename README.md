# Content OS

Personal content operating system: capture references from Telegram, let an agent file
them, then plan, produce and track every piece of content across Instagram, YouTube and X.

## What it does

- Send an Instagram, YouTube, X or TikTok link to a Telegram bot.
- The backend scrapes metadata, stores the thumbnail, and asks an LLM for a title,
  summary, hook, concept, adaptation and tags.
- You get a card back in the chat with buttons: **Shot**, **Edit**, **Schedule**,
  **Urgent**, **Archive**.
- Talk to the bot in plain language: "I shot 3, 7 and 12", "move this to editing",
  "what is ready to upload?".
- Open the web app for the library, the kanban pipeline, the calendar, and per-platform
  publish state.

## Stack

| Layer | Choice |
| --- | --- |
| Frontend | React 19, Vite, TypeScript, Tailwind v4, shadcn-style components, TanStack Router + Query |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, Pydantic v2 |
| Database | PostgreSQL (cloud) |
| Jobs | Postgres-backed queue with `SKIP LOCKED`, in-process worker |
| AI | OpenAI-compatible provider chain: OpenRouter → DeepSeek → custom; model fallbacks on 429 |
| Scraping | yt-dlp with a browser session (Instagram blocks anonymous requests) |
| Media | Cloudinary |
| Bot | Telegram Bot API webhook |

## Layout

```
backend/    FastAPI app, worker, alembic, tests
frontend/   Vite SPA
docs/       plan, decisions, specs, HANDOFF
mockups/    static UI and Telegram card previews (no build step)
```

## Quick start

```bash
cp .env.example .env            # fill in the values
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
pnpm install
pnpm run dev
```

Then open http://localhost:5173 and sign in with the PIN from `OWNER_PIN`.

Full context, known gaps and traps: [`docs/HANDOFF.md`](docs/HANDOFF.md).
Product and architecture plan: [`docs/`](docs/README.md).
