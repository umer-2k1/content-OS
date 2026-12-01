# 08 — Suggestions Beyond the Brief

Ranked by value-per-effort for a solo creator. Nothing here is assumed; pick what you want
and it becomes a phase or a spec.

## Do these — high value, low cost

| # | Idea | Why it matters | Cost |
| --- | --- | --- | --- |
| 1 | **Per-platform publish dots on every card** (IG / YT / X) | You explicitly forget where you posted. One row of dots answers it at a glance. | S — already in schema |
| 2 | **Stale-card nudges** | Cards rot in "Editing". A weekly digest of anything untouched 7+ days is the cheapest anti-rot mechanism. | S |
| 3 | **"Why I saved this" field** | One line, filled at capture time or by the agent. This *is* the context-loss fix, more than any AI summary. | S |
| 4 | **Reusable hook library** | Hooks are the highest-leverage unit of content. Every published item's hook gets saved and searchable. | S |
| 5 | **Keyboard-first command palette** | `⌘K` → search everything, jump anywhere, run actions. Biggest speed win on desktop. | S |
| 6 | **Duplicate detection with merge** | You will paste the same Reel twice. Silent dedupe + "merge notes?" beats a duplicate pile. | S |
| 7 | **Bulk stage moves** | Shooting sessions are 3–5 items. Moving them one by one kills the workflow. | S |
| 8 | **Undo toast on every mutation** | Destructive-trust. Make mistakes cheap. | S |

## Do these — medium value, medium cost

| # | Idea | Why | Cost |
| --- | --- | --- | --- |
| 9 | **Content templates** | Repeatable formats (listicle, demo, story) with a checklist of shots. Turns "what do I do" into "fill the template". | M |
| 10 | **Shot checklist per item** | Attach 3–6 shot items to a Recorded card so a shoot session is checklist-driven. | M |
| 11 | **Learnings loop** | After publishing, prompt one question: "What worked, what didn't?" Stored on the item, aggregated into a Learnings page. | M |
| 12 | **Repurposing tracker** | One IG Reel → YT Short → X thread → carousel, tracked as child items with a single parent idea. | M |
| 13 | **Weekly review page** | Sunday view: published, stuck, overdue, ideas added, decisions needed. | M |
| 14 | **AI idea generation from your own library** | "3 angles on this saved Reel for your channel" — grounded in your saved items, not generic. | M |
| 15 | **Time-boxed focus mode** | Pick a card → timer → only that card visible. For editing sessions. | M |
| 16 | **Music-to-content matching** | "Which of my tracks fits a fast-cut tech reel?" using mood + past usage. | M |

## Consider later — high value, high cost

| # | Idea | Why | Cost |
| --- | --- | --- | --- |
| 17 | **Analytics ingestion** (IG Graph API / YT Data API) | Views, retention, saves per published item; correlates hooks/music with performance. Real payoff, real oauth pain. | L |
| 18 | **Semantic search over your library** | "the reel about pricing psychology" without exact words. Phase 12 with Qdrant. | L |
| 19 | **Multi-platform auto-publish** | Actual uploads. Blocked by platform approval processes; keep as manual tracking until you need it. | XL |
| 20 | **Voice-note capture** | Telegram voice → transcript → new note or item update. Great on mobile. | M |
| 21 | **Shared read-only board** | Send a link to a collaborator. Adds multi-user surface; only when needed. | L |

## Explicitly recommended against (for now)

- **Team workspaces / roles** — single owner, adds auth complexity with no payoff.
- **Real-time collaboration** — nobody else edits.
- **Custom rich-text editor** — markdown + preview is enough.
- **Mobile native app** — responsive + PWA covers it.
- **Microservices** — one backend, split later if ever.
- **Redis/BullMQ** — Postgres job table is sufficient at this volume.

## My pick of 5 to add to v1

1. "Why I saved this" field (#3)
2. Publish dots on cards (#1)
3. Stale nudges (#2)
4. Bulk stage moves (#7)
5. Undo on every mutation (#8)

All five are cheap, and together they remove the three ways this project usually dies:
context loss, forgotten posts, and a graveyard of stale cards.
