# 13 — Decision Log

Append-only. Newest at the bottom. Never edit an old entry — supersede it.

---

## D-001 · v1 scope is the core loop
**Decision:** Ship capture → library → kanban → calendar → per-platform publish states
first. Music, Creators, Notes and the AI-settings panel follow in that order after the core
loop is in daily use.
**Alternatives rejected:** all 9 sections in one release (nothing usable until the end,
~6 weeks, schema risk without feedback); core + libraries (middle ground, still delays first
use).
**Consequence:** phases 1–7 of `09-roadmap.md` run before 8–11. Telegram capture lands in
week 1.

---

## D-002 · Full LangGraph agent from v1, not a command parser
**Decision:** All 13 tools, multi-turn memory, chained actions, plan-then-act within one
turn. LangGraph `AsyncPostgresSaver` checkpoints so a deploy mid-conversation is safe.
**Alternatives rejected:** deterministic intent parser (~2 days, works always, feels
robotic — fails the brief's central promise); 5-tool hybrid (~6 days).
**Consequence:** phase 4 grows to ~10 days. Mitigations required because free models pick
wrong tools as tool count rises:
- tool schemas generated from Pydantic, strict, few optional args
- mandatory disambiguation when >1 match; never guess silently
- every tool call logged in `ai_messages` with name, args, result, model
- 20 golden utterance→tool tests in `tests/ai/`
- fallback chain OpenRouter → DeepSeek, and a "tool call rejected" retry-once path

---

## D-003 · Three publishing destinations
**Decision:** 1 Instagram account, 1 YouTube channel, 1 X account. Per-destination state
lives in `content_publish_targets` (one row each), not a boolean flag.
**Consequence:** the table stays; no account-filter UI needed beyond the 3 fixed rows.

---

## D-004 · Five pipeline stages stay
**Decision:** Idea → Recorded → Editing → Ready → Published, as specced. No merge based on
shot-to-edit timing; the stage is measurable and can be merged later from real usage data.
**Consequence:** no schema impact; board built with 5 columns.

---

## D-005 · Capture volume 10–50 items/week
**Decision:** Design for hundreds, not thousands. TanStack Query pagination + grid
virtualisation only above 200 cards; full-text search in Postgres (`tsvector` + `pg_trgm`);
Qdrant deferred to phase 12.
**Consequence:** no need for a dedicated search service or aggressive triage automation in v1.

---

## D-006 · Telegram is the capture path from day one
**Decision:** Bot + webhook + capture pipeline are built before the pipeline board. Web
quick-add exists as a fallback, not the primary path.
**Consequence:** phase ordering in `09-roadmap.md` is: 0 foundation → 1 auth → 2 content core
→ 3 capture → 4 telegram + agent → 5 board → 6 targets → 7 calendar.
