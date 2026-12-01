# 04 — Backend API

Base path: `/api/v1`. OpenAPI at `/api/v1/openapi.json` (disabled in prod except for owner).

## Auth model

PIN is the only user-facing credential. The API never accepts the PIN on any route other
than `/auth/pin`.

```
POST /auth/pin            { pin }        → 204 + Set-Cookie(access 15m, refresh 30d)
POST /auth/refresh                       → 204, rotates refresh token
POST /auth/logout                        → 204, revokes this session
GET  /auth/me                            → user + active devices
DELETE /auth/sessions/{id}               → revoke a device
PATCH /auth/pin          { pin, new_pin }→ rotate PIN, revoke all sessions
```

- Access token: JWT HS256, 15 min, `sub=user_id`, `sid=session_id`.
- Refresh token: 32 random bytes, stored as SHA-256 hash in `sessions`.
- Cookies: `httpOnly`, `Secure`, `SameSite=Lax` for web; Bearer header also accepted for
  tooling.
- PIN failures: 5 attempts → 15 min lockout, then exponential. Argon2id, constant-time
  compare, uniform error message.
- All `/api/v1/*` except `/auth/pin`, `/auth/refresh`, `/health`, `/telegram/webhook`
  require auth.

## Conventions

- JSON only. `snake_case` on the wire.
- Pagination: `?limit=50&cursor=<opaque>`; response
  `{ items: [], next_cursor: null, total: 123 }`.
- Filtering: repeated query params, e.g. `?stage=editing&stage=ready&priority=high`.
- Sorting: `?sort=-updated_at`.
- Timestamps: ISO-8601 UTC with `Z`.
- Errors:
```json
{ "error": { "code": "content_not_found", "message": "Content item not found",
             "details": { "id": "..." }, "request_id": "..." } }
```
  Standard codes: `unauthorized`, `pin_locked`, `not_found`, `validation_error`,
  `conflict`, `rate_limited`, `upstream_failed`, `ai_unavailable`.

## Routes

### Content
```
GET    /content                  list + filter (stage, priority, platform, tag, q, due, archived)
POST   /content                  manual create (URL or freeform idea)
GET    /content/{id}             full detail incl. stage history, music, notes, targets
PATCH  /content/{id}             title, notes, stage, priority, due_at, scheduled_for, tags
DELETE /content/{id}             soft delete
POST   /content/{id}/restore
POST   /content/{id}/stage       { to_stage, reason? }  → writes stage event
POST   /content/{id}/retry       re-run scrape/AI when processing=failed
POST   /content/{id}/capture     { url } manual capture (same pipeline as Telegram)
GET    /content/{id}/history     stage events
POST   /content/{id}/targets     { social_account_id } attach destination
PATCH  /content/{id}/targets/{target_id}
       { state, published_at, published_url, notes }   → mark published per platform
DELETE /content/{id}/targets/{target_id}
GET    /content/{id}/notes       linked notes
POST   /content/{id}/notes/{note_id}   link
DELETE /content/{id}/notes/{note_id}   unlink
POST   /content/{id}/music/{track_id}  attach track
```

### Pipeline
```
GET /pipeline                    → all stages with items (single call for the board)
PUT /pipeline/reorder            { stage, ordered_ids: [] } → position column
```

### Social accounts
```
GET    /accounts
POST   /accounts        { platform, handle, display_name, profile_url }
PATCH  /accounts/{id}
DELETE /accounts/{id}
```

### Music
```
GET    /music            ?genre=&mood=&tag=&q=&favorite=
POST   /music            { url? , title?, artist? }
GET    /music/{id}
PATCH  /music/{id}
DELETE /music/{id}
POST   /music/{id}/enrich
```

### Creators
```
GET    /creators         ?platform=&niche=&tag=&q=
POST   /creators         { name, bio?, notes?, profiles: [{platform,handle,profile_url}] }
GET    /creators/{id}
PATCH  /creators/{id}
DELETE /creators/{id}
POST   /creators/{id}/profiles
DELETE /creators/{id}/profiles/{profile_id}
POST   /creators/{id}/enrich   (optional: derive avatar/bio from a profile URL)
```

### Notes
```
GET    /notes            ?category=&tag=&q=&pinned=&content_id=
POST   /notes            { title, body_md?, category?, content_item_ids? }
GET    /notes/{id}
PATCH  /notes/{id}
DELETE /notes/{id}
POST   /notes/{id}/attachments   multipart
DELETE /notes/{id}/attachments/{attachment_id}
```

### Tags
```
GET /tags
POST /tags               { name, color? }
PATCH /tags/{id}
DELETE /tags/{id}
POST /tags/link          { tag_id, entity_type, entity_id }
DELETE /tags/link
```

### Calendar
```
GET /calendar            ?from=2026-01-01&to=2026-01-31&kind=due|scheduled|published|all
                         → grouped per day, includes priority + stage
```

### Search (unified)
```
GET /search?q=...&types=content,music,creators,notes&limit=20
→ { content: [], music: [], creators: [], notes: [], took_ms: 41 }
```

### AI
```
GET  /ai/providers
POST /ai/providers        { name, base_url?, api_key }
PATCH /ai/providers/{id}  { api_key?, is_enabled? }
DELETE /ai/providers/{id}
POST /ai/providers/{id}/test          → { ok, latency_ms, models_visible, error? }

GET  /ai/models            ?provider=&free=&tools=&vision=&q=
POST /ai/models/sync       → fetch catalogues, upsert, return diff counts
GET  /ai/models/{model_id}

GET  /ai/settings
PATCH /ai/settings        { default_model_id, capture_model_id, chat_model_id, temperature }

POST /ai/chat             { message, thread_id? } → SSE stream of tokens + tool events
GET  /ai/threads
GET  /ai/threads/{id}/messages
DELETE /ai/threads/{id}
```

### Settings & system
```
GET  /settings            → timezone, app prefs, channels of notification
PATCH /settings
GET  /health              → { status, db, ai, storage, version }
GET  /stats               → counts per stage, due today, overdue, published this month
```

### Telegram
```
POST /telegram/webhook   (no auth; verified via X-Telegram-Bot-Api-Secret-Token)
GET  /telegram/status    → bot username, webhook ok, allowed chats
POST /telegram/webhook/register  → setWebhook with secret + allowed_updates
```

## SSE stream contract for `/ai/chat`

```
event: token      data: {"text":"Moved"}
event: tool       data: {"name":"update_content","args":{...},"status":"running"}
event: tool       data: {"name":"update_content","status":"ok","result":{...}}
event: card       data: {"content_item_id":"...","patch":{...}}   // UI applies immediately
event: done       data: {"thread_id":"...","tokens":412}
event: error      data: {"code":"ai_unavailable"}
```

The SPA applies `card` patches to the React Query cache so a Telegram-style conversation
updates the board in place.

## Rate limits

Per session: 120 req/min general, 20 req/min for `/ai/chat`, 10/hour for `/ai/models/sync`,
5/min for `/auth/pin` per IP. Implemented as a Postgres or in-memory token bucket — no Redis
needed at this scale.

## Contract generation

`openapi-typescript` generates `frontend/src/lib/api/schema.d.ts` from the FastAPI schema.
Run in CI; a mismatch fails the build. This is why the frontend and backend can be separate
deployables without drifting.
