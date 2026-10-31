# Content OS

A pipeline for turning saved Instagram Reels into an organized, publish-ready content library, from discovery to publishing.

## What it does
- Share a Reel to a Telegram bot to capture it
- A Python scraper (`insta-reel/`) pulls the Reel's metadata through Instagram's GraphQL endpoint
- Metadata is enriched with AI (OpenRouter) and stored so Reels can be tagged, organized, and scheduled

## Status
Active build. The Instagram metadata scraper works today; capture, enrichment, and publishing are being wired together. Full product scope is in `PRD.md`.

## Run
```bash
# Instagram Reel metadata scraper
cd insta-reel
python graphql_api_media_shrtcode_info.py
```
