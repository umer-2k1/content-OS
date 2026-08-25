# Project Overview

## Product

Umer Content OS is a private, single-owner content workflow system for Instagram Reel ideas. Umer shares a public Reel to an assigned Telegram bot, and the system preserves the source data and AI-generated context from discovery through publishing.

The primary user experience is "Find -> Share -> Forget": Umer should be able to return weeks later and immediately understand why a Reel was saved and what to make from it.

## Users and Access

- Umer is the sole MVP user.
- Dashboard and remote MCP access are private and authenticated.
- Multi-user tenancy, team collaboration, and monetization are out of scope for the MVP.

## Product Behavior

- Telegram bots are assigned to content channels and capture Instagram Reel URLs.
- The system detects duplicate URLs or Instagram media IDs, retains source URLs even when processing fails, and records retryable jobs.
- A TypeScript port of the supplied scraper retrieves public Reel data and preserves the raw source payload.
- OpenRouter generates title, category, format, summary, hook, concept, adaptation, tags, and available audio context.
- Reels move through Ideas, Shoot, Edit, and Published. Batch shooting sessions, notes, status history, and publishing details preserve workflow context.
- The dashboard supports queue management, reel detail, search, and filters.
- A secured remote HTTP MCP server supports library lookup, workflow updates, queue queries, and publishing summaries.

## Data

Store content channels, Telegram integrations, Reels, source URLs, media IDs, preserved scraper JSON, AI metadata, user notes, status history, processing jobs, shooting sessions, and publishing details in Supabase PostgreSQL. Preserve external source URLs and JSONB metadata rather than downloading Reel media.

## Technical Direction

- Next.js, React, TypeScript, and Tailwind CSS.
- Supabase PostgreSQL and Auth.
- Telegram Bot API, OpenRouter, and a TypeScript Instagram scraper.
- Vercel hosts the Next.js app and remote HTTP MCP endpoint; Vercel Cron processes queued and retryable work.
- Production domain: `umer2k1.com`.

## Current State

The repository contains the approved product and build plans, a Python scraper reference under `insta-reel/`, and a verified Next.js application scaffold under `web/`. The first product feature, private owner access and the application shell, has not started.

## Planned Work

1. Private owner access and app shell.
2. Content channels and Telegram bot integration management.
3. Supabase Reel workflow foundation.
4. Ideas, Shoot, Edit, and Published workflow queues.
5. Reel context detail page.
6. Telegram Reel capture and duplicate handling.
7. TypeScript Instagram source processing.
8. OpenRouter enrichment, processing jobs, and retries.
9. Library search and filtering.
10. Remote MCP interface.
11. Deployment readiness.

## Constraints

- Support public Instagram Reels only for the MVP.
- Keep the system private and single-owner in v1.
- Use a private bearer credential for remote MCP access; OAuth is deferred.
- Do not silently add a test runner. Establish testing deliberately once the scaffold and project commands are known.
