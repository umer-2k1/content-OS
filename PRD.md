# Product Requirements Document — Umer Content OS

## 1. Product Abstract

**Umer Content OS** is a personal content management system designed to help creators manage Instagram Reel ideas from **discovery to publishing**.

The system allows Umer to simply share an Instagram Reel to a Telegram bot. The application automatically processes the Reel using an existing Python scraper, enriches the extracted data using an OpenRouter AI model, and stores everything in Supabase.

The content can then be managed through a simple workflow:

**Ideas → Shoot → Edit → Published**

An MCP server will also allow Umer to interact with his content library using natural language, such as:

> "I shot Reel 12."

> "Show me the Reels I haven't edited."

---

# 2. Background / Problem

Umer creates content in batches rather than creating and editing one Reel at a time.

His current workflow is:

```text
Find Reel on Instagram
        ↓
Save/share Reel to WhatsApp
        ↓
Collect many Reel links
        ↓
Shoot 3–5 Reels in one session
        ↓
Edit them days/weeks later
```

The main problem is **context loss**.

When Umer returns to a Reel after several days, he may not remember:

* Why he saved it
* What the Reel was about
* The original hook
* The format
* The audio
* What he wanted to recreate
* Whether he already shot it
* Which Instagram account it belongs to

The WhatsApp group also becomes increasingly difficult to manage because hundreds of Reel links accumulate.

The goal is to create an **external memory for the entire content workflow** without requiring Umer to manually maintain another database.

---

# 3. Product Goal

The core experience should be:

> **Find → Share → Forget**

Umer shares a Reel to Telegram, and the system remembers and organizes everything else.

---

# 4. Tech Stack

### Frontend

* **Next.js**
* React
* TypeScript
* Tailwind CSS

### Backend

* Next.js API Routes / Serverless Functions
* Vercel

### Database

* **Supabase / PostgreSQL**

### AI

* **OpenRouter**
* Free models where possible

### Scraping / Metadata

* Existing **Python Instagram scraper**
* No Apify required

### Communication

* **Telegram Bot API**

### AI Interface

* **MCP Server**

### Domain

* `umer2k1.com`

---

# 5. Core Features

## 5.1 Telegram Reel Capture

Umer shares an Instagram Reel directly to a Telegram bot.

```text
Instagram
   ↓
Share
   ↓
Telegram Bot
   ↓
Application
```

No dashboard URL input should be required.

---

## 5.2 Automatic Reel Processing

After receiving the Reel:

```text
Telegram
   ↓
Instagram URL
   ↓
Python Scraper
   ↓
JSON
   ↓
OpenRouter AI
   ↓
Supabase
```

The original scraper JSON is preserved.

---

## 5.3 AI Metadata

AI analyzes the scraper data and generates useful context:

* Title
* Category
* Format
* Summary
* Hook
* Concept
* Suggested adaptation
* Tags
* Audio information when available from source data

The AI is used for **understanding and organization**, not scraping.

---

# 6. Content Channels

Umer can manage multiple Instagram accounts/channels.

Example:

```text
AI Engineering
Personal
Build in Public
```

Each Reel belongs to a Content Channel.

---

# 7. Telegram Bot Management

The dashboard allows Umer to:

* Add Telegram Bot
* Name the bot
* Assign it to a Content Channel
* Enable/disable it

Example:

```text
AI Reel Bot
      ↓
AI Engineering

Personal Reel Bot
      ↓
Personal
```

This automatically determines where a Reel belongs.

---

# 8. Content Workflow

Every Reel moves through:

```text
IDEA
 ↓
SHOOT
 ↓
EDIT
 ↓
PUBLISHED
```

The dashboard provides separate sections for each stage.

---

# 9. Ideas

Displays all captured Reel ideas.

Each Reel card shows:

* Thumbnail
* Title
* Category
* Format
* Channel
* Creator
* Audio
* Short summary
* Status

Action:

**Add to Shoot**

---

# 10. Shoot

Umer can select multiple Reels for a shooting session.

Example:

```text
☑ Reel #12
☑ Reel #14
☑ Reel #18
☑ Reel #21

Add to Shoot
```

The Shoot section acts as the **shooting queue**.

---

# 11. Edit

After shooting, Umer can mark Reels as shot.

Example:

> "I shot Reels 12, 14 and 18."

Through MCP, those Reels automatically move to the Edit stage.

When editing later, Umer can open the Reel and see all its original context.

---

# 12. Reel Context Page

Each Reel should have a detail page containing:

* Original Reel
* Thumbnail
* Creator
* Caption
* Audio
* AI title
* Category
* Format
* Summary
* Hook
* Concept
* Suggested adaptation
* User notes
* Channel
* Status
* Status history

This solves the **"I don't remember what I wanted to make"** problem.

---

# 13. Published

After editing, a Reel can be moved to Published.

Store:

* Published date
* Published Reel URL
* Channel
* Notes

---

# 14. MCP Server

MCP provides a natural-language interface to the content database.

Examples:

> "I shot Reel 12."

> "Move Reel 18 to editing."

> "What Reels have I shot but haven't edited?"

> "Show me five ideas from my AI channel."

> "What was Reel 27 about?"

> "How many Reels did I publish this month?"

MCP can both **read and update** the Content OS.

---

# 15. Search & Filtering

Search Reels by:

* Title
* Category
* Creator
* Caption
* Audio
* Tags
* Channel
* Status
* Notes

Filters:

```text
Channel
Status
Category
Format
Date
```

---

# 16. Duplicate Detection

If Umer sends the same Reel again, the system should detect it using:

* Instagram URL
* Instagram media ID

Instead of creating another record:

> ⚠️ Reel already exists as #127.

---

# 17. Error Handling

If scraping fails, the Reel URL should still be saved.

If AI fails:

```text
Reel: Saved
AI Metadata: Pending
```

Both scraping and AI processing should be retryable.

---

# 18. Database Structure

Core tables:

```text
content_channels
telegram_integrations
reels
reel_ai_metadata
reel_status_history
processing_jobs
```

---

# 19. MVP Success Criteria

The MVP should allow Umer to:

1. Share a Reel from Instagram to Telegram.
2. Automatically scrape and process it.
3. Automatically assign it to the correct channel.
4. View AI-generated context.
5. Move Reels between Ideas, Shoot, Edit and Published.
6. Shoot multiple Reels in one session.
7. Update Reel status through MCP.
8. Return weeks later and immediately understand the Reel.
9. Manage multiple Instagram content channels.
10. Use the entire system without manually maintaining a spreadsheet or database.

---

# 20. Core Principle

> **Umer captures the content. The system remembers the context.**
