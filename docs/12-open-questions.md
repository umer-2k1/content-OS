# 12 — Decisions Needed From You

Everything else is decided. These 8 answers unblock Phase 0. Each has my recommendation.

## Blocking

### 1. Existing `web/` Next.js app
The brief specifies Vite + shadcn, so `web/` is superseded. It contains only the starter
page.
**Recommend:** scaffold `frontend/`, then delete `web/` in its own commit after the new app
renders. **Alternative:** keep it as a scratchpad.

### 2. Thumbnail storage
**Recommend:** Cloudflare R2 (S3-compatible, no egress fee). **Alternative:** Supabase
Storage if you already host Gal there. Either way keys go in `.env`.

### 3. Backend host
**Recommend:** Render Starter ($7, always warm, simplest). **Alternative:** Fly.io (cheaper
at idle, more config).

### 4. Repo history for the 300 commits
This repo already has 9 commits and the genesis-kit scaffolding.
**Recommend:** keep history, add commits forward. **Alternative:** fresh `content-os-v2`
repo if you want a clean graph.

## Decisions that affect scope

### 5. Which suggestion add-ons go into v1?
My pick of five, from `08-suggestions.md`: "why I saved this" field, publish dots on cards,
stale nudges, bulk stage moves, undo on every mutation.
**Recommend:** all five (cheap, high leverage). Confirm or trim.

### 6. Analytics in v1?
Requires Instagram Graph API + YouTube Data API OAuth, app review, and token refresh. That is
a project on its own.
**Recommend:** defer to v2. Track manually (views typed in) if you want the learning loop
early.

### 7. Voice notes via Telegram
Nice on mobile, adds transcription cost/keys.
**Recommend:** defer to phase 13, ship text first.

### 8. Does the app need to work fully offline / installable?
**Recommend:** PWA install + offline shell only (phase 14). No offline writes.

## Already decided (no action needed)

| Decision | Value |
| --- | --- |
| Frontend | React + Vite + TS + Tailwind v4 + shadcn/ui |
| Backend | Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic |
| DB | Cloud PostgreSQL (you provide the URL) |
| Vector | Qdrant Cloud, phase 12, optional |
| AI | LangGraph + LiteLLM, OpenRouter primary, DeepSeek secondary |
| Auth | 6-digit PIN → JWT cookie + refresh session rows |
| Queue | Postgres job table + in-process worker (no Redis) |
| Timezone | `Asia/Karachi` default, configurable |
| Deploy | Vercel (frontend) + Render/Fly (backend), separate |

## Keys I will need in `.env` before Phase 0 verification

Required: `DATABASE_URL`, `SECRET_KEY`, `ENCRYPTION_KEY`, `OWNER_PIN`.

Needed by phase:

| Phase | Keys |
| --- | --- |
| 3 | `OPENROUTER_API_KEY`, `S3_*` (thumbnails), `INSTAGRAM_SCRAPER_MODE` |
| 4 | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `TELEGRAM_ALLOWED_CHAT_IDS` |
| 11 | `DEEPSEEK_API_KEY` (optional) |
| 12 | `QDRANT_URL`, `QDRANT_API_KEY` |

`.env` and `frontend/.env` are already created and git-ignored. Only `.env.example` is
committed.

## Sign-off

Approve or amend, then I start at Phase 0:

- [ ] Mockup approved (`mockups/index.html`)
- [ ] Architecture approved (`02-architecture.md`)
- [ ] Schema approved (`03-database.md`)
- [ ] Roadmap approved (`09-roadmap.md`)
- [ ] Answers to questions 1–8 above
