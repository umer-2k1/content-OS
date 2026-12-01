# 01 — Vision & Scope

## One sentence

A personal content operating system: capture references from Telegram in one tap, let an
agent file them, then plan, produce, and track every piece of content across Instagram and
YouTube from one responsive app.

## The real problem

Not "I need a database". The problem is **context decay**:

1. A saved Reel loses its meaning in 48 hours. You remember *that* it was good, not *why*.
2. References live in WhatsApp, notes in Apple Notes, songs in a Spotify playlist, creators
   in a follow list, deadlines in your head.
3. When you sit down to shoot, you must re-discover everything you already decided.

Content OS is external memory for the pipeline. Capture must cost ~2 seconds. Everything
else is the system's job.

## Jobs to be done

| JTBD | Today | With Content OS |
| --- | --- | --- |
| Save a reference | Copy link → paste in WhatsApp | Share to Telegram bot → filed automatically |
| Decide what to shoot | Scroll a group chat | Pipeline + priority + calendar |
| Remember a track | Search Spotify history | Music library with usage notes |
| Study a creator | Nothing | Creators library with per-platform profiles |
| Keep learnings | Nowhere | Notes linked to content items |
| Know what is left to post | Memory | Per-platform publish targets |

## Users

Exactly one: the owner. No teams, no roles, no sign-up. Multi-tenant is explicitly out of
scope; the schema stays single-owner but keys everything by `user_id` so a second user
would not require a rewrite.

## In scope for v1

- PIN login, single session model, device list
- Telegram capture: URL → scrape → AI enrich → card
- Conversational updates via Telegram ("shot this", "move to editing", "due friday")
- Content library with search, filter, tags
- Kanban pipeline: **Idea → Recorded → Editing → Ready → Published**
- Per-platform publish targets (IG accounts, YT channels), each with own state
- Calendar: month / week / day, deadlines optional
- Music library with AI-extracted track metadata
- Creators library with multi-platform profiles
- Notes / learnings, attachable to content items
- AI & model settings: providers, keys, default model, per-task model, connectivity test
- Live model catalogue from OpenRouter + DeepSeek
- Unified search across content, music, creators, notes

## Explicitly out of scope for v1

- Direct publishing to Instagram/YouTube APIs (we track state, we don't upload)
- Analytics ingestion from platform APIs
- Multi-user / sharing / public pages
- Mobile native apps (responsive web + PWA install instead)
- Audio file hosting (music is reference links, not media)
- Team approvals, client work, invoicing

## Success criteria

1. Sharing a Reel to Telegram produces a complete, useful card with no further input.
2. "I shot 3, 7 and 12" moves three cards, correctly, without clarification.
3. Cold return after 3 weeks: every card still explains itself.
4. Adding content, music, a creator, or a note takes under 15 seconds on a phone.
5. No spreadsheet, no WhatsApp, no second app for content planning.
6. Every screen usable at 390px wide.

## Non-negotiables

- Capture must never lose a link. If scraping or AI fails, the URL is still saved and marked
  `pending` — retryable, visible, never silently dropped.
- Nothing is deleted hard. Archive instead, so history survives.
- The app must be usable with AI disabled entirely (manual entry), so a bad API key never
  blocks work.
