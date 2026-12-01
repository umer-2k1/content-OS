# 09 — Roadmap (14 Phases)

Each phase ends in a **working, deployable state** and its own specs. No phase depends on a
phase after it. Estimated effort assumes focus, not calendar time.

| Phase | Name | Ships | Exit criteria | Est. |
| --- | --- | --- | --- | --- |
| 0 | Foundation | `backend/` skeleton, `frontend/` Vite + shadcn, CI, env wiring, `/health` | `verify` job green; app boots locally; empty SPA renders with theme | 1–2 d |
| 1 | Auth & shell | PIN login, JWT/refresh, device list, sidebar shell, route guards | Wrong PIN locked after 5; session survives refresh; logout revokes | 1–2 d |
| 2 | Content core | Content CRUD, library grid, filters, tags, detail page | Can add an item manually and see it filtered by stage/priority/tag | 2–3 d |
| 3 | Capture pipeline | URL → scrape → thumbnail → AI enrich → card (manual paste first) | Paste an IG Reel URL in the app → complete card in <20 s; failures retryable | 3–4 d |
| 4 | Telegram + agent | Webhook, allowlist, cards + buttons, LangGraph chat agent | Share from phone → card in chat and in app; "I shot this" moves it | 3–4 d |
| 5 | Pipeline board | Kanban, drag/drop, reorder, stage events, undo | Move cards across all 5 stages; history recorded; keyboard works | 2–3 d |
| 6 | Publishing targets | Social accounts CRUD, per-account state/dates/URLs | One item shows IG published, YT not uploaded, each independently settable | 1–2 d |
| 7 | Calendar | Month/week/day, due + scheduled + published, drag reschedule, reminders | Overdue and due-today visible and correct in your timezone | 2–3 d |
| 8 | Music library | Tracks, URL capture, AI metadata, tags/moods, usage links | Add a song link → titled track with mood; link to a content item | 2 d |
| 9 | Creators library | Creators + multi-platform profiles, niche, tabs | One creator with IG+YT+X links, filterable by platform/niche | 2 d |
| 10 | Notes & KB | Markdown notes, categories, attachments, link to content | Write a learning, attach to a published item, find it via search | 2–3 d |
| 11 | AI settings | Providers, encrypted keys, live model catalogue, per-task routing, test | Add key → sync catalogue → switch chat model → test passes | 2–3 d |
| 12 | Unified + semantic search | `/search` across all domains, Qdrant indexing, URL state | Search a phrase, get content/music/creators/notes grouped | 2–3 d |
| 13 | Analytics & reminders | Stats, learnings loop, digests, stale nudges, usage/cost view | Dashboard numbers match DB; daily digest arrives at 09:00 | 3 d |
| 14 | Polish & release | Mobile pass, a11y pass, PWA, error states, deploy, docs, handoff | `HANDOFF.md` lets a cold agent resume; production deploy smoke-tested | 2–3 d |

**Total ≈ 30–40 focused days.** Every phase is independently useful — stopping after phase 4
already solves capture.

> **Locked order (D-001):** phases 0 → 7 run first as the core loop. Music, Creators, Notes and
> AI settings (8–11) follow only after the core loop is used daily. Phase 4 is a full
> LangGraph agent with all 13 tools (D-002), so budget ~10 days there.

## Dependency graph

```
0 ─▶ 1 ─▶ 2 ─▶ 3 ─▶ 4
              └─▶ 5
              └─▶ 6 ─▶ 7
              └─▶ 8
              └─▶ 9
              └─▶ 10
1 ─▶ 11 ─▶ 12
2 ─▶ 13 ─▶ 14
```

## Phase 0 detail (the one that must be right)

1. `backend/` — FastAPI app factory, settings via pydantic-settings, structlog, `/health`,
   Alembic init, Dockerfile, `ruff` + `mypy` + `pytest`.
2. `frontend/` — Vite React TS, Tailwind v4, shadcn init, TanStack Router/Query, base layout,
   theme tokens, `apiClient`, `.env` wiring.
3. CI — `.github/workflows/verify.yml` running backend lint/type/test + frontend
   lint/type/build.
4. Docs — `AGENTS.md` updated to the new stack, `docs/` linked, `HANDOFF.md` started.
5. Remove the superseded `web/` Next.js scaffold **only after** the new frontend renders.

Nothing in Phase 1+ starts until Phase 0's exit criteria pass.

## Cutting scope if time is short

Priority order for a usable personal system:
`0 → 1 → 2 → 3 → 4 → 5 → 6 → 7`.
Music, creators, and notes are additive — valuable, but they do not block the core capture →
produce → publish loop.

## Definition of done (every phase)

- Spec exists, was reviewed, and is committed.
- Code merged with tests for service + API layers.
- `verify` (lint + typecheck + tests + build) green.
- Manual walkthrough recorded in the phase log.
- `docs/HANDOFF.md` updated with what changed and what is next.
- Feature logged in `ai-genesis-kit/history/`.
