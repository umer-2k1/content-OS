# 03 — Database Schema

PostgreSQL 15+. Async SQLAlchemy models mirror this exactly. Every table has:

- `id uuid primary key default gen_random_uuid()` (or `bigserial` for high-volume logs)
- `created_at timestamptz not null default now()`
- `updated_at timestamptz not null default now()` (trigger-maintained)
- `user_id uuid not null references users(id)` on owner-scoped tables

Soft delete: `deleted_at timestamptz null` on `content_items`, `music_tracks`,
`creators`, `notes`. All queries filter `deleted_at is null` by default.

## Enums

```sql
content_stage      : idea | recorded | editing | ready | published | archived
priority           : low | medium | high | urgent
processing_state   : pending | running | done | failed | skipped
platform           : instagram | youtube | twitter | tiktok | other
publish_state      : not_uploaded | scheduled | published
source_kind        : reel | video | short | post | thread | article | other
job_status         : queued | running | succeeded | failed | dead
```

## Core tables

### users
```sql
users(
  id uuid pk,
  email text unique,
  pin_hash text not null,          -- argon2id
  display_name text,
  timezone text not null default 'Asia/Karachi',
  failed_pin_attempts int not null default 0,
  locked_until timestamptz,
  created_at, updated_at
)
```

### sessions
```sql
sessions(
  id uuid pk,
  user_id uuid fk,
  refresh_token_hash text not null,  -- sha256, never stored raw
  user_agent text,
  ip inet,
  device_label text,
  last_seen_at timestamptz,
  expires_at timestamptz not null,
  revoked_at timestamptz,
  created_at
)
index: (user_id, revoked_at), (refresh_token_hash)
```

### tags (shared across domains)
```sql
tags(id uuid pk, user_id fk, name citext, slug text, color text, created_at)
unique(user_id, slug)
```

### tag_links — polymorphic, one table instead of five
```sql
tag_links(
  id bigserial pk,
  tag_id uuid fk,
  entity_type text not null,   -- 'content' | 'music' | 'creator' | 'note'
  entity_id uuid not null,
  created_at
)
unique(tag_id, entity_type, entity_id)
index(entity_type, entity_id)
```

## Content

### content_items
The central object. A reference (saved Reel) and a produced video are the same row at
different stages — that is deliberate, so the pipeline never needs a copy step.

```sql
content_items(
  id uuid pk,
  user_id uuid fk,
  title text not null,                 -- AI title or "Untitled reel" fallback
  slug text,                           -- stable human ref, e.g. "reel-127"
  source_platform platform not null,
  source_kind source_kind not null default 'reel',
  source_url text not null,
  source_url_normalized text not null, -- used for dedupe
  source_media_id text,                -- IG shortcode / YT video id
  creator_name text,                   -- denormalised display copy
  creator_id uuid fk creators,         -- optional link to creator library
  caption text,
  thumbnail_url text,                  -- public URL
  thumbnail_key text,                  -- storage key
  duration_seconds int,
  posted_at timestamptz,               -- original publish date of the reference

  summary text,                        -- AI
  hook text,                           -- AI: the opening hook of the reference
  concept text,                        -- AI: what the idea is
  adaptation text,                     -- AI: how to adapt it
  ai_meta jsonb not null default '{}', -- raw enrichment payload, never lossy
  scraper_raw jsonb not null default '{}',

  stage content_stage not null default 'idea',
  priority priority not null default 'medium',
  processing processing_state not null default 'pending',
  processing_error text,

  due_at timestamptz,                  -- optional deadline
  scheduled_for timestamptz,           -- planned publish date
  notes text,                          -- owner's free text

  archived_at timestamptz,
  deleted_at timestamptz,
  created_at, updated_at
)
unique(user_id, source_url_normalized) where deleted_at is null
index(user_id, stage, priority, due_at)
index(user_id, scheduled_for)
index on to_tsvector(title || caption || summary) -- GIN, for search
```

### content_stage_events (audit + "what happened when")
```sql
content_stage_events(
  id bigserial pk,
  content_item_id uuid fk on delete cascade,
  from_stage content_stage,
  to_stage content_stage not null,
  changed_by text not null,        -- 'owner' | 'telegram' | 'ai' | 'system'
  reason text,
  created_at
)
index(content_item_id, created_at desc)
```

### social_accounts
Your destinations — IG accounts and YT channels.

```sql
social_accounts(
  id uuid pk,
  user_id uuid fk,
  platform platform not null,
  handle text not null,             -- @name or channel handle
  display_name text,
  profile_url text,
  avatar_url text,
  is_active boolean not null default true,
  sort_order int not null default 0,
  created_at, updated_at
)
unique(user_id, platform, handle)
```

### content_publish_targets
One row per (content item, destination). This is what makes
"posted on IG but not on YouTube" real.

```sql
content_publish_targets(
  id uuid pk,
  content_item_id uuid fk on delete cascade,
  social_account_id uuid fk,
  state publish_state not null default 'not_uploaded',
  scheduled_for timestamptz,
  published_at timestamptz,
  published_url text,
  notes text,
  created_at, updated_at
)
unique(content_item_id, social_account_id)
index(social_account_id, state)
```

## Music

```sql
music_tracks(
  id uuid pk,
  user_id uuid fk,
  title text not null,
  artist text,
  source_platform platform not null default 'other',
  source_url text,
  source_url_normalized text,
  genre text,
  mood text,
  duration_seconds int,
  artwork_url text,
  usage_notes text,                -- "works well for fast cuts / transitions"
  personal_rating smallint,        -- 1..5
  is_favorite boolean not null default false,
  ai_meta jsonb not null default '{}',
  ai_state processing_state not null default 'pending',
  created_at, updated_at, deleted_at
)
unique(user_id, source_url_normalized) where source_url_normalized is not null
```

### content_music (which track was used where)
```sql
content_music(
  id bigserial pk,
  content_item_id uuid fk on delete cascade,
  music_track_id uuid fk,
  usage_note text,           -- "used in the intro"
  created_at
)
unique(content_item_id, music_track_id)
```

## Creators

```sql
creators(
  id uuid pk,
  user_id uuid fk,
  name text not null,
  bio text,
  avatar_url text,
  niche text,
  notes text,
  ai_state processing_state not null default 'done',
  created_at, updated_at, deleted_at
)

creator_profiles(                      -- one row per platform account
  id uuid pk,
  creator_id uuid fk on delete cascade,
  platform platform not null,
  handle text not null,
  profile_url text not null,
  follower_count int,
  is_primary boolean not null default false,
  created_at
)
unique(creator_id, platform, handle)
index(platform, handle)
```

A creator with IG + YT + X is one `creators` row and three `creator_profiles` rows. The
Creators page tabs by platform by joining on `creator_profiles`.

## Notes

```sql
notes(
  id uuid pk,
  user_id uuid fk,
  title text not null,
  body_md text not null default '',
  category text,                       -- 'technique' | 'hook' | 'learning' | 'idea' | ...
  is_pinned boolean not null default false,
  ai_meta jsonb not null default '{}',
  created_at, updated_at, deleted_at
)

note_attachments(
  id uuid pk,
  note_id uuid fk on delete cascade,
  storage_key text not null,
  file_name text not null,
  mime_type text,
  size_bytes bigint,
  created_at
)

note_links(                           -- note ↔ content item, both directions useful
  id bigserial pk,
  note_id uuid fk on delete cascade,
  content_item_id uuid fk on delete cascade,
  relation text not null default 'reference', -- 'learning' | 'idea' | 'reference'
  created_at
)
unique(note_id, content_item_id)
```

## Jobs & webhooks

```sql
processing_jobs(
  id uuid pk,
  user_id uuid fk,
  kind text not null,               -- 'capture' | 'ai_enrich' | 'reindex' | 'reminder'
  entity_type text,
  entity_id uuid,
  status job_status not null default 'queued',
  attempts int not null default 0,
  max_attempts int not null default 3,
  run_after timestamptz not null default now(),
  locked_at timestamptz,
  locked_by text,
  last_error text,
  payload jsonb not null default '{}',
  created_at, updated_at
)
index(status, run_after) where status in ('queued','failed')
```

Postgres `select ... for update skip locked` gives a safe worker claim without Redis.

```sql
telegram_messages(                   -- raw inbound, for replay & debugging
  id bigserial pk,
  update_id bigint unique,
  chat_id bigint not null,
  message_id bigint,
  kind text,                         -- 'url' | 'text' | 'photo' | 'callback'
  text text,
  payload jsonb not null,
  handled_at timestamptz,
  error text,
  created_at
)

telegram_chats(
  id uuid pk,
  user_id uuid fk,
  chat_id bigint unique not null,
  title text,
  is_allowed boolean not null default true,
  last_seen_at timestamptz
)
```

## AI configuration

```sql
ai_providers(
  id uuid pk,
  user_id uuid fk,
  name text not null,                -- 'openrouter' | 'deepseek' | 'custom'
  base_url text,
  api_key_encrypted text not null,   -- AES-GCM, key from env
  is_enabled boolean not null default true,
  last_checked_at timestamptz,
  last_check_ok boolean,
  last_check_error text,
  created_at, updated_at
)
unique(user_id, name)

ai_models(                           -- synced catalogue, not hand-written
  id uuid pk,
  provider_id uuid fk on delete cascade,
  model_id text not null,            -- 'deepseek/deepseek-chat'
  display_name text,
  description text,
  context_window int,
  input_price_per_m numeric,
  output_price_per_m numeric,
  is_free boolean not null default false,
  supports_vision boolean not null default false,
  supports_tools boolean not null default false,
  raw jsonb not null default '{}',
  synced_at timestamptz not null default now()
)
unique(provider_id, model_id)

ai_settings(                         -- singleton per user
  user_id uuid pk,
  default_model_id text,
  capture_model_id text,             -- metadata extraction
  chat_model_id text,                -- conversational agent
  embed_model_id text,
  temperature numeric not null default 0.3,
  updated_at
)

ai_threads(
  id uuid pk,
  user_id uuid fk,
  channel text not null,             -- 'telegram' | 'web'
  external_id text,                  -- telegram chat_id
  title text,
  state jsonb not null default '{}', -- LangGraph checkpoint pointer
  created_at, updated_at
)
unique(user_id, channel, external_id)

ai_messages(
  id bigserial pk,
  thread_id uuid fk on delete cascade,
  role text not null,
  content text,
  tool_name text,
  tool_payload jsonb,
  model_id text,
  tokens_in int, tokens_out int,
  latency_ms int,
  created_at
)
```

## Search indexes

Start with Postgres, migrate to Qdrant in phase 12:

```sql
create index content_search_idx on content_items
  using gin (to_tsvector('simple',
    coalesce(title,'') || ' ' || coalesce(caption,'') || ' ' || coalesce(summary,'')
    || ' ' || coalesce(notes,'')));
-- plus trigram for typo tolerance on titles
create extension if not exists pg_trgm;
```

## Relationships at a glance

```
users ─┬─ sessions
       ├─ social_accounts ─┬─ content_publish_targets ─┐
       ├─ content_items ───┴──────────────────────────┘
       │        ├─ content_stage_events
       │        ├─ content_music ── music_tracks
       │        ├─ note_links ── notes
       │        └─ creator_id ── creators ── creator_profiles
       ├─ tags ── tag_links (polymorphic)
       ├─ ai_providers ── ai_models
       └─ ai_threads ── ai_messages
```

## Migration policy

- Every schema change = one Alembic revision = its own commit.
- Revisions are forward-only in production; destructive changes ship as expand → migrate →
  contract across three commits.
- `alembic upgrade head` is part of backend startup on deploy.
