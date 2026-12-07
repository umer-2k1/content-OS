"""Conversational agent for Telegram.

A tool-calling loop, not a prompt chain: the model chooses a tool, the tool validates and
writes, the model summarises. Tool schemas come from Python, so the model can only ask for
operations that exist.

State that must survive a deploy lives in the database (recent turns, pending
clarification), never in process memory.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.content import ContentItem, ContentStage, Priority
from app.models.user import User
from app.services import content as content_service

log = get_logger(__name__)

MAX_STEPS = 5
HISTORY_TURNS = 8
MAX_TOOL_RESULT = 1200

SYSTEM_PROMPT = """You are the assistant inside Content OS, a personal content pipeline for one creator.

Rules:
- Be brief. One or two sentences, plus the result. No preamble.
- Act, do not ask, when the target is unambiguous.
- If a tool returns several candidates, ask one short question listing them by number.
- Never invent content ids, titles or dates. Use the tools.
- Dates: output ISO 8601 in the owner's timezone when you call a tool.
- When you move or update something, state what changed.
- Plain text only. No markdown, no asterisks, no backticks. Telegram shows them literally."""


@dataclass
class ToolContext:
    db: AsyncSession
    user: User


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "find_content",
            "description": "Search saved content by words, stage or priority.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "stage": {"type": "string", "enum": [s.value for s in ContentStage]},
                    "priority": {"type": "string", "enum": [p.value for p in Priority]},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_content",
            "description": "Full detail for one item, by id or slug.",
            "parameters": {
                "type": "object",
                "properties": {"id_or_slug": {"type": "string"}},
                "required": ["id_or_slug"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_content",
            "description": "Change stage, priority, due date, scheduled date, title or notes for one item.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_or_slug": {"type": "string"},
                    "stage": {"type": "string", "enum": [s.value for s in ContentStage]},
                    "priority": {"type": "string", "enum": [p.value for p in Priority]},
                    "due_at": {"type": "string", "description": "ISO 8601 datetime"},
                    "scheduled_for": {"type": "string", "description": "ISO 8601 datetime"},
                    "title": {"type": "string"},
                    "notes": {"type": "string"},
                },
                "required": ["id_or_slug"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bulk_set_stage",
            "description": "Move several items to the same stage, e.g. after a shooting session.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id_or_slugs": {"type": "array", "items": {"type": "string"}},
                    "stage": {"type": "string", "enum": [s.value for s in ContentStage]},
                },
                "required": ["id_or_slugs", "stage"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "pipeline_counts",
            "description": "How many items sit in each stage.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_music",
            "description": "Search the music library by words or category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "category": {
                        "type": "string",
                        "description": "instrumental, lo-fi, ambient, cinematic, electronic, energetic, corporate, hip-hop, acoustic, upbeat",
                    },
                    "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_creators",
            "description": "Search saved creators by name or niche.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "library_counts",
            "description": "Counts for content, music, creators and notes.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_note",
            "description": "Save a note or learning. Optionally link it to content ids.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "body": {"type": "string"},
                    "category": {"type": "string"},
                    "content_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title"],
            },
        },
    },
]


async def _resolve(ctx: ToolContext, ref: str) -> ContentItem | None:
    """Accepts a uuid, a slug such as reel-101, or a number such as 101."""
    ref = ref.strip()
    try:
        item = await content_service.get_item(ctx.db, ctx.user.id, uuid.UUID(ref))
        return item
    except (ValueError, content_service.ContentError):
        pass

    slug = ref if ref.startswith("reel-") else f"reel-{ref.lstrip('#')}"
    return (
        await ctx.db.scalars(
            select(ContentItem).where(
                ContentItem.user_id == ctx.user.id,
                ContentItem.slug == slug,
                ContentItem.deleted_at.is_(None),
            )
        )
    ).first()


def _summary(item: ContentItem) -> dict:
    return {
        "id": str(item.id),
        "slug": item.slug,
        "title": item.title,
        "stage": item.stage.value,
        "priority": item.priority.value,
        "due_at": item.due_at.isoformat() if item.due_at else None,
        "creator": item.creator_name,
    }


async def run_tool(ctx: ToolContext, name: str, args: dict) -> dict:
    """Executes one tool call. Errors are returned to the model, never raised."""
    try:
        if name == "find_content":
            items, _ = await content_service.list_items(
                ctx.db,
                ctx.user.id,
                stages=[ContentStage(args["stage"])] if args.get("stage") else None,
                priorities=[Priority(args["priority"])] if args.get("priority") else None,
                search=args.get("query"),
                limit=int(args.get("limit", 5)),
            )
            return {"count": len(items), "items": [_summary(item) for item in items]}

        if name == "get_content":
            item = await _resolve(ctx, str(args["id_or_slug"]))
            if item is None:
                return {"error": "not found"}
            return {
                **_summary(item),
                "summary": item.summary,
                "hook": item.hook,
                "concept": item.concept,
                "notes": item.notes,
                "source_url": item.source_url,
            }

        if name == "update_content":
            item = await _resolve(ctx, str(args["id_or_slug"]))
            if item is None:
                return {"error": "not found"}
            stage = args.get("stage")
            if stage:
                await content_service.move_stage(
                    ctx.db, item, ContentStage(stage), changed_by="ai"
                )
            patch = {}
            if args.get("priority"):
                patch["priority"] = Priority(args["priority"])
            for field in ("title", "notes"):
                if args.get(field):
                    patch[field] = args[field]
            for field in ("due_at", "scheduled_for"):
                if args.get(field):
                    patch[field] = _parse_dt(args[field])
            if patch:
                item = await content_service.update_item(ctx.db, item, patch)
            return {"ok": True, "item": _summary(item)}

        if name == "bulk_set_stage":
            moved = []
            missing = []
            for ref in args.get("id_or_slugs", []):
                item = await _resolve(ctx, str(ref))
                if item is None:
                    missing.append(str(ref))
                    continue
                await content_service.move_stage(
                    ctx.db, item, ContentStage(args["stage"]), changed_by="ai"
                )
                moved.append(item.slug or str(item.id))
            return {"moved": moved, "missing": missing}

        if name == "pipeline_counts":
            return {"counts": await content_service.stage_counts(ctx.db, ctx.user.id)}

        if name == "find_music":
            from app.models.music import MusicTrack
            from app.services.music_taxonomy import normalise

            stmt = select(MusicTrack).where(
                MusicTrack.user_id == ctx.user.id, MusicTrack.deleted_at.is_(None)
            )
            if args.get("query"):
                stmt = stmt.where(MusicTrack.title.ilike(f"%{args['query']}%"))
            if args.get("category"):
                stmt = stmt.where(MusicTrack.genre == (normalise(args["category"]) or args["category"]))
            rows = (await ctx.db.scalars(stmt.limit(int(args.get("limit", 10))))).all()
            return {
                "count": len(rows),
                "items": [
                    {"title": t.title, "artist": t.artist, "category": t.genre, "mood": t.mood}
                    for t in rows
                ],
            }

        if name == "find_creators":
            from app.models.creator import Creator

            stmt = select(Creator).where(
                Creator.user_id == ctx.user.id, Creator.deleted_at.is_(None)
            )
            if args.get("query"):
                stmt = stmt.where(Creator.name.ilike(f"%{args['query']}%"))
            rows = (await ctx.db.scalars(stmt.limit(10))).all()
            return {
                "count": len(rows),
                "items": [
                    {
                        "name": c.name,
                        "niche": c.niche,
                        "profiles": [p.profile_url for p in c.profiles],
                    }
                    for c in rows
                ],
            }

        if name == "library_counts":
            from sqlalchemy import func as sa_func

            from app.models.creator import Creator
            from app.models.music import MusicTrack
            from app.models.note import Note

            async def count(model) -> int:
                return int(
                    await ctx.db.scalar(
                        select(sa_func.count())
                        .select_from(model)
                        .where(model.user_id == ctx.user.id, model.deleted_at.is_(None))
                    )
                    or 0
                )

            stages = await content_service.stage_counts(ctx.db, ctx.user.id)
            return {
                "content": sum(v for k, v in stages.items() if k != "archived"),
                "by_stage": stages,
                "music": await count(MusicTrack),
                "creators": await count(Creator),
                "notes": await count(Note),
            }

        if name == "create_note":
            note = Note(
                user_id=ctx.user.id,
                title=str(args["title"])[:240],
                body_md=str(args.get("body") or ""),
                category=args.get("category"),
            )
            ctx.db.add(note)
            await ctx.db.commit()
            await ctx.db.refresh(note)
            return {"ok": True, "note_id": str(note.id)}

        return {"error": f"unknown tool {name}"}
    except Exception as exc:  # a tool bug must not end the conversation
        log.warning("agent.tool_failed", tool=name, error=str(exc)[:200])
        return {"error": str(exc)[:200]}


def _parse_dt(value: str) -> datetime:
    text = value.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


async def _chat(messages: list[dict], tools: list[dict], model: str) -> dict:
    """One completion with tools. Uses the same provider chain as enrichment."""
    from app.ai.client import _providers, model_for  # local import keeps cycles out

    last_error = ""
    attempted: list[str] = [model]
    for candidate in (m.strip() for m in settings.ai_model_fallbacks.split(",")):
        if candidate and candidate not in attempted:
            attempted.append(candidate)

    for model_name in attempted:
      for name, base_url, api_key in _providers():
        body = {
            "model": model_for(name, model_name),
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.2,
        }
        try:
            async with httpx.AsyncClient(timeout=settings.ai_request_timeout_seconds) as client:
                response = await client.post(
                    f"{base_url.rstrip('/')}/chat/completions",
                    json=body,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                        **(
                            {"x-opencode-session": settings.ai_session_id}
                            if name == "custom"
                            else {}
                        ),
                    },
                )
            if response.status_code >= 400:
                last_error = f"{name}: HTTP {response.status_code} {response.text[:160]}"
                log.warning("agent.provider_failed", provider=name, status=response.status_code)
                continue
            try:
                return response.json()["choices"][0]["message"]
            except (ValueError, KeyError, IndexError) as exc:
                last_error = f"{name}: unusable response ({exc})"
                continue
        except (httpx.HTTPError, KeyError) as exc:
            last_error = f"{name}/{model_name}: {type(exc).__name__} {exc}".strip()
            continue
    raise RuntimeError(last_error or "no provider")


async def handle_message(
    db: AsyncSession,
    user: User,
    text: str,
    history: list[dict[str, Any]] | None = None,
    chat_model: str | None = None,
) -> str:
    """Runs the loop and returns the reply text. Raises on total provider failure."""
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for turn in (history or [])[-HISTORY_TURNS:]:
        if turn.get("role") in {"user", "assistant"} and turn.get("content"):
            messages.append({"role": turn["role"], "content": turn["content"][:1500]})
    messages.append({"role": "user", "content": text[:2000]})

    resolved_model = chat_model or settings.default_chat_model
    ctx = ToolContext(db=db, user=user)

    for _ in range(MAX_STEPS):
        message = await _chat(messages, TOOLS, resolved_model)
        tool_calls = message.get("tool_calls") or []

        if not tool_calls:
            return (message.get("content") or "").strip() or "Done."

        messages.append(
            {"role": "assistant", "content": message.get("content"), "tool_calls": tool_calls}
        )
        for call in tool_calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            result = await run_tool(ctx, name, args)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id", name),
                    "content": json.dumps(result)[:MAX_TOOL_RESULT],
                }
            )

    return "I stopped after several steps. Try a more specific instruction."
