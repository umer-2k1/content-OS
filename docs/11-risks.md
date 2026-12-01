# 11 — Risks & Limits

## High risk

### 1. Instagram scraping breaks
Instagram actively blocks unauthenticated metadata access. Login-walled Reels return nothing.

- **Mitigation (tiered):** try `oEmbed` → try `?__a=1&__d=dis` GraphQL → fall back to
  cookie-authenticated fetch → fall back to "URL saved, add details manually".
- **Never** let failure lose the link. Card ships with the URL and `processing=failed`.
- Cookie-based scraping risks account lockout. Use a throwaway account if used at all, and
  keep it out of the default path.
- Accept the reality: **scraping is best-effort, saving is guaranteed.**

### 2. Free model instability
Free OpenRouter models rate-limit, change names, or get deprecated mid-project.

- Model IDs are DB rows, not constants. The catalogue sync refreshes them.
- Fallback chain + visible per-task model choice + a "AI disabled" mode.
- Migration path to DeepSeek/paid is one settings change.

### 3. Telegram is the single capture path
If the bot is down or you are on a device without Telegram, capture stops.

- PWA share-target as a second entry point (phase 14).
- Web quick-add always works.
- Offline shell caches the last library view.

## Medium risk

### 4. Free-tier hosting cold starts
Render free spins down; webhooks time out and Telegram retries.

- Paid starter ($7) recommended, or Fly.io with a min machine count of 1.
- Idempotency makes retries harmless either way.

### 5. Timezone bugs
Deadlines are the most-wrong thing in task apps. "Tomorrow" computed server-side in UTC
silently becomes yesterday.

- Owner timezone is a stored column, `date-fns-tz` on the frontend, `zoneinfo` on the
  backend, and an explicit echoed confirmation in Telegram replies.
- Golden tests for DST and midnight boundaries.

### 6. PIN auth is only 6 digits
1M combinations is small; online brute force is the attack, not hash cracking.

- Argon2id + 5-attempt lockout + IP rate limit + uniform errors + no PIN in URL ever.
- Device sessions are revocable from Settings.
- If you ever expose this publicly, add a second factor. Not needed for a personal tool.

### 7. Data model churn
Publish targets, tags, and note links touch many tables. Late schema changes are painful.

- Phase 2 schema is reviewed and frozen before Phase 3 writes to it.
- All schema changes go through Alembic; expand → migrate → contract.

## Low risk but worth stating

### 8. AI quality on free models
Summaries may be shallow or hallucinate a hook. Mitigation: prompts versioned, golden test
set, and the summary is always editable — you correct it, the system learns nothing but it
never blocks you.

### 9. Storage drift
Thumbnails referenced but deleted, or orphaned in R2. Mitigation: nightly reconcile job in
phase 13 (optional).

### 10. Scope creep
This brief is large. Mitigation: the phase order in `09-roadmap.md` — capture → library →
Telegram → pipeline is a usable product by phase 5.

## Third-party dependencies you must own

| Service | Purpose | Failure mode | Fallback |
| --- | --- | --- | --- |
| Telegram Bot API | capture + chat | bot stops | web quick-add |
| OpenRouter | AI | rate limit / outage | DeepSeek → AI disabled |
| DeepSeek | AI fallback | outage | OpenRouter |
| Cloud PostgreSQL | everything | downtime | none — this is fatal, pick a reliable host |
| R2 / S3 | thumbnails | images 404 | source URL still stored |
| Qdrant Cloud | semantic search | unavailable | Postgres FTS |
| Vercel | frontend | outage | static fallback deploys |
| Render/Fly | backend | cold start | keep 1 instance warm |

## What I would refuse to build

- Anything that auto-posts to Instagram or YouTube without official API approval and rate
  limits. It gets accounts banned.
- Anything that stores your Instagram password.
- Scraping at a scale that looks like abuse (bulk, parallel). One URL per message, sequential.

## Legal / ToS note

Saving public metadata for personal use is one thing; redistributing scraped media is another.
This system stores **links, thumbnails, and text summaries** for personal reference. Do not add
features that re-host or redistribute the original video.
