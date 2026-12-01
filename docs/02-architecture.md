# 02 — Architecture

## Topology

```
                    ┌───────────────────────┐
  Instagram/YT ───▶ │  Telegram Bot API     │
                    └───────────┬───────────┘
                                │ webhook (signed secret)
                                ▼
┌──────────────┐   REST    ┌──────────────────────────┐      ┌──────────────┐
│  Vite SPA    │ ────────▶ │  FastAPI (uvicorn)       │─────▶│ PostgreSQL   │
│  React + TS  │  Bearer   │  api / services / jobs   │      │ (cloud)      │
│  Vercel      │ ◀──────── │  Render / Fly.io         │      └──────────────┘
└──────────────┘           │                          │      ┌──────────────┐
                           │  LangGraph agent ────────┼─────▶│ OpenRouter   │
                           │  LiteLLM router          │      │ DeepSeek     │
                           └────────────┬─────────────┘      └──────────────┘
                                        │ optional, phase 12
                                        ▼
                                   ┌──────────┐
                                   │  Qdrant  │  (cloud, semantic search)
                                   └──────────┘
```

Three deployables, independently versioned:

| Piece | Host | Notes |
| --- | --- | --- |
| `frontend/` | Vercel | Static SPA, no server functions |
| `backend/` | Render (web service) or Fly.io | Long-running, needs background workers |
| PostgreSQL | Neon / Supabase / Railway (your cloud URL) | Must support `pgvector` if we skip Qdrant |
| Qdrant | Qdrant Cloud | Phase 12, optional |

## Stack decisions

### Frontend — React 19 + Vite + TS + Tailwind v4 + shadcn/ui

| Need | Choice | Why |
| --- | --- | --- |
| Build | Vite 7 | Instant HMR, trivial Vercel static deploy |
| Routing | TanStack Router | Type-safe routes + search-param state for filters |
| Data | TanStack Query | Cache, retry, optimistic updates for kanban/status |
| UI kit | shadcn/ui | Copy-in components, full control, no library lock-in |
| Icons | lucide-react | Ships with shadcn |
| Forms | react-hook-form + zod | Shared validation schemas |
| Kanban DnD | dnd-kit | Keyboard accessible, mobile touch |
| Calendar | FullCalendar (dayGrid + timeGrid) | Real month/week/day without building one |
| Charts | Recharts | Analytics phase |
| Toasts | sonner | shadcn standard |
| Dates | date-fns + date-fns-tz | Owner timezone correctness |

No custom CSS files beyond `index.css` (Tailwind entry + design tokens). All styling is
utility classes and shadcn variants. No CSS-in-JS.

### Backend — Python 3.12 + FastAPI

| Need | Choice | Why |
| --- | --- | --- |
| Framework | FastAPI + uvicorn | Async, typed, OpenAPI for free |
| ORM | SQLAlchemy 2.0 async + asyncpg | Mature, typed, migrations via Alembic |
| Validation | Pydantic v2 | Shared shape with frontend types (generated) |
| Migrations | Alembic | Every schema change is a committed migration |
| Auth | PIN → JWT (httpOnly cookie) + refresh token rows | Simple UX, real session records |
| Hashing | argon2-cffi for PIN, `secrets` for tokens | PIN is only 6 digits — needs slow hashing + lockout |
| Background work | Postgres-backed `processing_jobs` + in-process worker pool | No Redis/local infra; jobs survive restart |
| Scraping | `yt-dlp` (YouTube), `instaloader`/GraphQL (Instagram), `httpx` | Existing scraper logic ports over |
| Logging | `structlog` JSON | Parseable on Render |
| Tests | pytest + pytest-asyncio + httpx AsyncClient | Runs against a throwaway schema |

### AI — LangGraph + LiteLLM + OpenRouter

- **LiteLLM** is the only place model strings exist. Swapping provider = config change.
- **LangGraph** owns conversation state, tool calls, and the capture pipeline as a graph —
  not a prompt chain. Nodes are testable units.
- **OpenRouter** primary; **DeepSeek** secondary. Free-tier models first; paid models are
  selectable per task, not assumed.
- **Qdrant** deferred. Phase 12 adds semantic search; before that, Postgres full-text search
  (`tsvector`) covers library search.

### Storage for thumbnails

Recommendation: **Cloudflare R2** (S3-compatible, zero egress cost) with `boto3`, storing only
a key in Postgres. Alternative if you prefer one vendor: Supabase Storage. Decision needed —
see `12-open-questions.md`. Never store image bytes in Postgres.

## What replaces the existing `web/` Next.js app

The current `web/` folder is a stock Next.js scaffold from an earlier plan. The brief now
specifies Vite + separate FastAPI. Proposal:

1. Keep `web/` untouched until Phase 0.
2. Phase 0 scaffolds `frontend/` and `backend/`.
3. After the first working vertical slice, delete `web/` in its own commit
   (`chore: remove superseded Next.js scaffold`).

Nothing is lost — it contains no product code.

## Repository layout (target)

```
content-OS/
├── docs/                     # this plan + specs
├── mockups/                  # static wireframes (approved before code)
├── frontend/                 # Vite + React + shadcn
│   ├── src/
│   │   ├── routes/           # TanStack Router file routes
│   │   ├── components/ui/    # shadcn primitives
│   │   ├── components/       # composed app components
│   │   ├── features/         # per-domain logic (content, music, creators, notes, ai)
│   │   ├── lib/              # api client, query client, utils
│   │   └── styles/
│   └── public/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # routers
│   │   ├── core/             # config, security, logging
│   │   ├── models/           # SQLAlchemy
│   │   ├── schemas/          # Pydantic
│   │   ├── services/         # business logic (no HTTP)
│   │   ├── jobs/             # worker + task definitions
│   │   ├── ai/               # graphs, tools, providers
│   │   └── integrations/     # telegram, scrapers, storage
│   ├── alembic/
│   └── tests/
└── .github/workflows/        # verify (lint+types+tests+build)
```

## Request lifecycle for capture (the critical path)

```
Telegram update
  → verify webhook secret + chat allowlist
  → persist raw message (never lose it)                       commit
  → enqueue job: capture(url, chat_id)
  → 200 OK to Telegram within 5s   ← critical, never block the webhook

job: capture
  1. normalise + dedupe URL     → existing item? reply with link, stop
  2. insert content_item(status=idea, processing=pending)      commit
  3. scrape metadata            → success | failure(pending, retryable)
  4. extract thumbnail → R2
  5. AI enrich (title, summary, hook, tags, platform targets)   → may fail, stays pending
  6. optional intent parse ("tomorrow", "high priority") → apply
  7. notify Telegram: card summary + inline buttons
```

Every step is idempotent, keyed on `content_item.id`, so retries never duplicate.

## Why not serverless for the backend

Scrapying, AI calls, and LangGraph runs exceed typical serverless limits and need warm
processes plus a worker. A small always-on service is cheaper and simpler than juggling
queues and timeouts.

## Cost envelope (monthly, rough)

| Item | Est. |
| --- | --- |
| Vercel hobby | $0 |
| Render starter web + worker | $14 |
| Postgres (Neon free / paid small) | $0–19 |
| R2 (few hundred MB) | ~$0 |
| OpenRouter free models | $0 (rate-limited) |
| Qdrant Cloud free tier | $0 |
| Total | **$0–35** |

Free OpenRouter models are rate-limited and inconsistent. The model settings page exists
precisely so a slow/broken free model can be swapped per task without redeploying.
