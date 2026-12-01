# 05 — AI Layer (LangGraph + LiteLLM)

## Principles

1. **The graph is code, the prompt is data.** Nodes are plain Python functions with tests.
2. **The model never touches the database.** It calls tools; tools validate and write.
3. **Every tool call is auditable** in `ai_messages` with name, args, result.
4. **Degrade, never block.** If AI is down, capture still saves the URL and the app still
   works. `processing=failed` + retry button.
5. **Cheap model by default.** Free OpenRouter models for extraction; escalation is a
   per-task setting, not a hardcoded upgrade.

## Graphs

### Graph A — Capture / Enrich (`enrich_content`)

Deterministic pipeline with AI steps, not a conversation.

```
[load_item]
   → [dedupe_check] ──existing?──▶ [notify_duplicate] → END
   → [scrape]
        ├─ ok      → [normalize_metadata]
        └─ failure → [mark_scrape_failed] → [notify_saved_pending] → END
   → [fetch_thumbnail]        (R2 upload, best-effort)
   → [ai_extract]             structured JSON out
        ├─ ok      → [validate_schema]
        └─ failure → [mark_ai_pending] → [notify_saved_pending] → END
   → [apply_tags_and_links]   (auto-create tags, link creator if known)
   → [notify_ready]           Telegram card + buttons
   → END
```

`ai_extract` uses **structured output** (JSON schema enforced by LiteLLM
`response_format`), producing:

```json
{
  "title": "5 AI tools that replaced my whole workflow",
  "summary": "…2-3 sentences…",
  "hook": "the exact opening line / visual hook",
  "concept": "what the video actually is",
  "adaptation": "how to make this for your channel",
  "content_type": "listicle|tutorial|story|talking_head|demo|other",
  "tags": ["ai", "tools", "workflow"],
  "language": "en",
  "safety": { "is_promotional": false, "is_duplicate_of": null }
}
```

### Graph B — Conversational Agent (`chat_agent`)

Stateful, tool-calling loop, one thread per Telegram chat.

```
[ingest_message]
   → [resolve_intent]        (caption + last 6 messages + pending clarifications)
   → route:
        ├─ capture_url     → [capture_tool]        → [reply]
        ├─ update_content  → [find_tool] → [confirm_if_ambiguous] → [update_tool] → [reply]
        ├─ query           → [query_tool]          → [reply]
        ├─ clarify         → [ask_question]        → END (await reply)
        └─ smalltalk       → [reply]
   → [persist_turn] → END
```

Ambiguity rule: if a tool must act on a content item and more than one candidate matches,
the graph asks **one** disambiguating question with inline keyboard buttons and stores the
pending action in graph state. It never guesses silently.

### Graph C — Semantic Q&A (`ask_library`, phase 12)

```
[embed_query] → [qdrant_search(top_k=12)] → [rerank_if_available] → [answer_with_citations]
```
Answers must cite `content_item_id`s so the UI can show the cards it referenced.

## Tools (function-calling surface)

| Tool | Args | Effect |
| --- | --- | --- |
| `capture_url` | `url`, `intent?` | enqueue capture job |
| `find_content` | `query?`, `stage?`, `priority?`, `platform?`, `due_before?`, `limit?` | read |
| `get_content` | `id_or_slug` | read one, full context |
| `update_content` | `id`, `patch{stage,priority,due_at,scheduled_for,notes,title}` | write + stage event |
| `bulk_update_stage` | `ids[]`, `stage` | "I shot 3, 7, 12" |
| `mark_published` | `id`, `platform`, `url?`, `published_at?` | per-target write |
| `add_music` | `url_or_title`, `notes?` | create + enrich |
| `find_music` | `query`, `mood?`, `genre?` | read |
| `add_creator` | `name`, `profiles[]`, `notes?` | create |
| `find_creator` | `query` | read |
| `create_note` | `title`, `body_md`, `link_content_ids?` | write |
| `search_all` | `query` | unified read |
| `stats` | `window` | counts |
| `ask_clarification` | `question`, `options[]` | pauses graph |

Tool schemas are generated from Pydantic models, so the LLM sees exactly what the DB
accepts. Validation errors are returned to the model as text and retried once, then
surfaced to the user.

## Time & intent normalisation

Relative language is resolved **server-side in the owner's timezone**, never by the model:

- Model outputs `{ "due_at_phrase": "next Monday" }` or a tool arg `due_phrase`.
- `services/timeparse.py` uses `dateparser` with `tz=Asia/Karachi`, `RELATIVE_BASE=now`.
- Result is echoed back: *"Due Monday 8 Dec, 6:00 pm"* so a wrong parse is obvious.
- If parsing is ambiguous and the deadline matters, the agent asks.

Priority words → enum: `urgent|asap|immediately|news` → `urgent`;
`important|high priority` → `high`; `whenever|later|someday` → `low`.

## Memory

| Layer | Store | Scope |
| --- | --- | --- |
| Turn buffer | `ai_messages` (last 12) | per thread |
| Pending action | LangGraph checkpoint (`ai_threads.state`) | survives restart |
| Durable prefs | `ai_settings`, `users.timezone` | global |
| Semantic memory | Qdrant collection `library` | phase 12 |

Checkpointing uses `AsyncPostgresSaver`, so a deploy mid-conversation does not lose the
pending "which of these 3 did you mean?" question.

## Model routing (LiteLLM)

```python
ROUTES = {
  "capture_extract": settings.capture_model_id or "openrouter/meta-llama/llama-3.3-70b-instruct:free",
  "chat_agent":       settings.chat_model_id    or "openrouter/deepseek/deepseek-chat-v3:free",
  "vision":           "openrouter/...vision-capable...",
  "embed":            "openrouter/text-embedding-3-small",
}
```

Router behaviour: timeout 45 s, 2 retries with jitter, fallback chain
`openrouter → deepseek → configured spare`. Fallback is logged on the message row so you can
see when a free model was rate-limited.

## Prompts

Stored as versioned files in `backend/app/ai/prompts/*.md` with a `version` front-matter
field. Every `ai_messages` row records the prompt version, so a quality regression is
traceable to a prompt change. Prompt edits are their own commits.

## Evaluation

`backend/tests/ai/` holds 20 golden cases (URL → expected fields; utterance → expected tool
call). Run with `pytest -m ai` when a key is present; skipped in CI without one. This is the
safety net that lets free models be swapped.

## Cost control

- Token budget per task type; hard cap per day (`ai_settings` + a `usage` table in phase 13).
- Long captions are truncated to 3k chars before extraction.
- Thumbnails are sent as URLs, not base64, wherever the model supports it.
- `cache_control` / prompt caching enabled when the provider supports it.
