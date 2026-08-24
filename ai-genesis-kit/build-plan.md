# Build Plan

## MVP

- [ ] 1. **Private owner access and app shell** - authenticate Umer and provide the responsive Content OS dashboard structure.
- [ ] 2. **Channels and Telegram bots** - create content channels and assign enabled Telegram bot integrations to them.
- [ ] 3. **Reel workflow foundation** - store Reels, notes, status history, publishing details, and batch shooting sessions in Supabase.
- [ ] 4. **Workflow queues** - manage Reels through Ideas, Shoot, Edit, and Published views with status transitions and batch shoot selection.
- [ ] 5. **Reel context page** - show the original source details, preserved scraper payload, AI context, notes, channel, and workflow history.
- [ ] 6. **Telegram Reel capture** - accept bot updates, validate Instagram URLs, assign the configured channel, and report duplicates safely.
- [ ] 7. **Instagram source processing** - port the existing scraper to TypeScript, normalize public Reel data, and retain the original JSON payload.
- [ ] 8. **AI enrichment and retries** - generate OpenRouter metadata, track processing jobs, preserve partial captures, and retry scraper or AI failures.
- [ ] 9. **Library search and filtering** - search Reel context and filter queues by channel, status, category, format, and date.
- [ ] 10. **Remote MCP interface** - expose private HTTP MCP tools for Reel lookup, workflow updates, queue queries, and publishing summaries.
- [ ] 11. **Deployment readiness** - configure Vercel, Supabase, cron processing, health checks, environment variables, and `umer2k1.com` for production.
