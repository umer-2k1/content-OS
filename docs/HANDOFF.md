# HANDOFF

Last updated: 2026-12-01

Read this first if you are resuming cold. It states what works, what does not, and
what to do next — no guessing.

## What exists and is verified

| Area | State | Evidence |
| --- | --- | --- |
| FastAPI app | works | `GET /api/v1/health` → 200, `/health/deep` reports db/ai/storage |
| Postgres schema | works | 17 tables, 6 alembic revisions applied to Neon |
| PIN auth | works | wrong PIN 401, 5 attempts → 423 lock, correct PIN → httpOnly cookies, `/auth/me` |
| Content library API | works | create, dedupe (409), list with filters/search, stage moves, soft delete |
| Instagram scraping | works | real reel `DgZt5KqJM1T` scraped via session cookies (anonymous is blocked) |
| YouTube scraping | works | `dQw4w9WgJXcQ` → title, creator, 213 s, thumbnail |
| Thumbnail storage | works | Cloudinary upload, `res.cloudinary.com` URL stored on the card |
| AI enrichment | works | title, summary, hook, concept, adaptation, why_saved, 5 tags |
| Model fallback | works | gemma 429 → nemotron answered, job still completed |
| Job queue + worker | works | claim/backoff/mark, `python -m app.jobs.worker` drains the queue |
| Telegram webhook | works | secret enforced (401), foreign chat ignored, duplicate `update_id` ignored |
| Telegram card | works | HTML card + inline keyboard, preview at `mockups/telegram-cards.html` |
| Conversational agent | works | tool-calling loop: counts, moves, lookups; "I shot reel-102 and reel-101" moved both |
| Vite SPA | works | login, dashboard, library, detail, pipeline, calendar, music, creators, notes, AI, settings |
| Light + dark theme | works | dark default, toggle in the top bar, `?theme=` override |
| CI | defined | `.github/workflows/verify.yml` (ruff + pytest + pnpm build) |

Test suite: **68 passing**. Lint: **clean**.

## Closed since the first handoff

| Item | How |
| --- | --- |
| AI model choice persistence | `ai_settings` table, read at call time by capture and chat |
| Manual kanban ordering | `position` column + `PUT /pipeline/reorder`, dnd-kit UI |
| Calendar write actions | FullCalendar `eventDrop` → `PATCH /content/{id}` |
| Reminders / digest | `app/jobs/reminder.py`, enqueued once per day by the worker |
| Search | ranked `tsvector` + trigram fallback, Qdrant-ready flag |
| Music enrichment | `app/jobs/enrich_music.py` via `JobKind.ai_enrich` |
| Note attachments | Cloudinary `upload_bytes` + upload/delete endpoints + editor UI |
| Analytics | `/analytics` endpoint and page (KPIs, weekly bars, stage funnel) |
| PWA | `vite-plugin-pwa`, manifest, icons, cached fonts and thumbnails |
| Frontend tests | vitest + testing-library, 20 tests, wired into CI |
| Rich text notes | Lexical editor, HTML stored beside a plain-text excerpt |

## What is not finished

1. **Semantic re-ranking** — the Qdrant path exists as a flag (`SEMANTIC_SEARCH_ENABLED`)
   but there is no client, no embedding calls, and no collection bootstrap. Ranked Postgres
   search is what actually runs.
2. **Analytics ingestion from Instagram/YouTube** — deliberately deferred; needs OAuth app
   review. Stats are pipeline maths only.
3. **Bulk actions in the UI** — the API supports per-item moves; multi-select is missing.
4. **Duplicate merge** — duplicates are refused with a 409 and a link, but two cards cannot
   be merged with their notes and targets combined.
5. **Templates, hook library, repurposing** — suggested, not built.
6. **Rate-limit reality** — free OpenRouter models return 429 often and answer in 30–50 s.
   The fallback chain hides most of it, but a paid key feels much better.
7. **Instagram cookies expire.** `backend/secrets/instagram-cookies.txt` is git-ignored:
   `yt-dlp --cookies-from-browser chrome --cookies backend/secrets/instagram-cookies.txt --skip-download <reel-url>`
   The card shows `Instagram session expired` when this happens.

## How to run it

```bash
# backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000

# worker (second terminal, same venv)
.venv/bin/python -m app.jobs.worker

# frontend
cd frontend
pnpm install
pnpm run dev          # http://localhost:5173
```

Login PIN comes from `OWNER_PIN` in `.env`. First successful login creates the owner row.

## Verification commands

```bash
cd backend && .venv/bin/ruff check app tests && .venv/bin/python -m pytest -q
cd frontend && pnpm run build
curl -s localhost:8000/api/v1/health/deep
```

## Deployment

- Backend: `render.yaml` defines a web service and a worker from `backend/Dockerfile`.
- Frontend: `frontend/vercel.json`, static SPA with history rewrites.
- After the first deploy, register the webhook once:
  `curl -X POST https://<api-host>/api/v1/telegram/webhook/register`
- `api.telegram.org` is blocked on the owner's home network. The webhook still works from
  the host (Render); local testing of the bot needs a VPN.

## Next three steps, in order

1. Persist AI model choice (`ai_settings` + read it in the client).
2. Reminder job: due-today and overdue digests to Telegram at 09:00 local.
3. Manual kanban ordering (`position` column + reorder endpoint).

## Traps found the hard way

- `app.models` must import every model. A missing import makes foreign keys unresolvable
  and the first flush dies with `NoReferencedTableError`.
- A column named `text` shadows `sqlalchemy.text` inside the same class body. Alias it.
- `yt-dlp` needs `ignore_no_formats_error: True` for metadata-only extraction.
- After `db.rollback()` the ORM object is expired; refresh before reading `attempts`.
- The cookies path in `.env` is repo-root relative; resolve against cwd, `backend/`, and the
  repo root.
- Telegram HTML needs escaping before formatting, or a caption containing `<` breaks send.
