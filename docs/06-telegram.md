# 06 — Telegram Integration

Telegram is the primary capture interface. It must feel like messaging an assistant, not
submitting a form.

## Setup

1. `@BotFather` → `/newbot` → token → `TELEGRAM_BOT_TOKEN`.
2. `@userinfobot` → your numeric id → `TELEGRAM_ALLOWED_CHAT_IDS`.
3. Deploy backend → `POST /telegram/webhook/register` with the secret.
4. Bot privacy: keep default (commands + replies). Shared links arrive as `message.text`.

Webhook registration:

```python
POST https://api.telegram.org/bot{TOKEN}/setWebhook
{
  "url": "https://api.umer2k1.com/telegram/webhook",
  "secret_token": TELEGRAM_WEBHOOK_SECRET,
  "allowed_updates": ["message", "callback_query", "edited_message"]
}
```

## Inbound rules

Every update passes through, in order:

1. **Secret header check** — `X-Telegram-Bot-Api-Secret-Token` must equal the configured
   secret. Reject otherwise (401, no body).
2. **`update_id` idempotency** — insert into `telegram_messages`; duplicate `update_id`
   returns 200 immediately. Telegram retries; this prevents double captures.
3. **Chat allowlist** — `chat_id` not in `telegram_chats` (or `is_allowed=false`) → reply
   once: "This bot is private." and stop.
4. **Persist raw payload**, then **return 200 within 5 s**. All work happens in the job
   worker. Never call the LLM inside the webhook handler.
5. **Ack** with a single short message: `⏳ Saving…` (only if processing takes >2 s).

## Message kinds handled

| Input | Behaviour |
| --- | --- |
| Instagram / YouTube / X / TikTok URL | capture pipeline |
| URL + text ("upload tomorrow", "high priority") | capture + intent parse from the same message |
| Free text with no URL | conversational agent (query / update) |
| Reply to a card message | the reply is scoped to that content item |
| Forwarded message / album | first URL wins, rest queued |
| Voice note | phase 13: transcribe → treat as text (flag it as optional) |
| Image | saved as attachment on the last touched content item |
| `/list`, `/today`, `/overdue` | quick read-only shortcuts |
| `/start` | one-time welcome + allowed-chat confirmation |

## Outbound card format

Capture result is a compact card, not a wall of text:

```
🎬 Snowflake Cortex: AI SQL that just works
📸 Instagram · @datawithbaraa · 0:42
🏷 ai, sql, demo
📝 The reel demos writing SQL with AI in 40 seconds…
💡 Hook: "Stop writing SQL by hand."
📌 Idea · Medium · Due —

[▶ Open original]  [🚀 Recorded]  [✏️ Editing]
[📅 Schedule]       [⚡ Urgent]     [🗑 Archive]
```

- Buttons are `callback_query` with `action:content_id` payloads (≤64 bytes).
- Every button edit updates the DB, edits the message in place, and appends a stage event.
- Duplicates: `⚠️ Already saved as #127 (Idea)` + `[Open]`.

## Conversation state

- One `ai_threads` row per `chat_id`, channel `telegram`.
- LangGraph checkpoint in `ai_threads.state` holds pending clarification + pending action.
- Context window sent to the model: last 12 messages, truncated to 6k chars.
- Slash commands bypass the agent (deterministic, cheap).

## Notification rules (phase 13)

| Event | Notification |
| --- | --- |
| Capture done | card |
| Capture failed | card + `[Retry]` button |
| Due today, 9:00 local | one digest, not per-item pings |
| Overdue >1 day | daily digest only |
| Ready-to-upload for 3+ days | nudge in weekly digest |
| Max | 3 messages/day unless you triggered them |

Quiet hours 22:00–08:00 local; digests queue to 08:05.

## Failure handling

- Telegram 429 → honour `retry_after`, retry up to 3 times, then drop with a log.
- Webhook 500 → Telegram retries with backoff; idempotency makes this safe.
- Bot blocked by owner → mark `telegram_chats.is_allowed=false`, stop sending, surface in
  Settings.
- If the bot token is invalid, `/health` reports `telegram: degraded` and the UI shows a
  banner.

## Security notes

- The bot is private: allowlist is the only gate. No PIN in chat.
- Never echo API keys, DB URLs, or stack traces to Telegram. Errors are short codes; details
  live in the app's error log view.
- `TELEGRAM_WEBHOOK_SECRET` must be rotated if leaked; `/telegram/webhook/register` reissues.
- Anyone who knows the bot handle cannot use it — but they can send updates that we reject
  and log. Rate-limit rejected chats to avoid log flooding.
