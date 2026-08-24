# Project Plan

## 1. Problem - What problem are we solving?

Umer loses the context behind saved Instagram Reel ideas while batching discovery, shooting, and editing. Umer Content OS captures a Reel through Telegram and retains its source and AI-generated context through publishing.

## 2. Users - Who is this for?

Umer is the sole MVP user. The dashboard and MCP endpoint are private and authenticated, while the data model remains suitable for future expansion.

## 3. Features - What does the MVP need?

- Capture Instagram Reel links through Telegram bots assigned to content channels.
- Scrape and preserve original Reel metadata, then generate AI organization metadata.
- Manage channels and Telegram bot integrations.
- Move Reels through Ideas, Shoot, Edit, and Published, including batch shooting sessions.
- View complete Reel context, add notes, search and filter the library, and detect duplicates.
- Retry failed scraping or AI processing without losing the captured URL.
- Use a secured remote MCP server to query and update the content library.

## 4. Data - What are we storing?

Content channels, Telegram integrations, Reels, source URLs and media IDs, preserved scraper JSON, AI metadata, user notes, workflow status history, processing jobs, shooting sessions, and publishing details.

## 5. Tech - What stack are we using?

Next.js, React, TypeScript, Tailwind CSS, Supabase PostgreSQL and Auth, Telegram Bot API, OpenRouter, a TypeScript port of the existing Instagram scraper, Vercel Cron, and a remote HTTP MCP server hosted with the application.

## 6. Monetize - How will this make money?

This is a private personal productivity tool for the MVP. Monetization is out of scope.

## 7. UI/UX - How should this look and feel?

A compact, responsive operational dashboard optimized for scanning work queues and recovering Reel context quickly. The Ideas, Shoot, Edit, and Published views prioritize clear status, channel, source, and next actions; detail pages present the complete original and AI-enriched context.

## 8. Deployment - Where and how will this ship?

Deploy the Next.js application and remote HTTP MCP endpoint to Vercel at `umer2k1.com`. Use Supabase for PostgreSQL and authentication, and Vercel Cron to process and retry queued work. Configure `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `OPENROUTER_API_KEY`, and `MCP_API_TOKEN`; provide a health endpoint and preserve source metadata in PostgreSQL JSONB rather than downloading Reel media.
