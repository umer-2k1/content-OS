"""Telegram webhook.

Order of checks is the security model:
1. verify the secret header
2. ignore a duplicate update_id (Telegram retries)
3. refuse any chat that is not the owner
4. persist, answer fast, do slow work outside the request
"""

from __future__ import annotations

import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Request,
    status,
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agent import handle_message
from app.core.config import settings
from app.core.db import SessionLocal, get_session
from app.core.deps import AuthContext, get_auth_context
from app.core.logging import get_logger
from app.integrations.telegram import client as telegram
from app.integrations.telegram.card import CardContent, build_card
from app.models.content import ContentItem, ContentStage, Priority
from app.models.conversation import AIMessage
from app.models.job import JobKind
from app.models.telegram import TelegramUpdate
from app.models.user import User
from app.services import content as content_service
from app.services import jobs as job_service
from app.services.ai_models import chat_model_for
from app.services.urls import extract_urls, parse_url

router = APIRouter(prefix="/telegram")
log = get_logger(__name__)

STAGE_BY_ACTION = {
    "rec": ContentStage.recorded,
    "edi": ContentStage.editing,
    "rea": ContentStage.ready,
    "arc": ContentStage.archived,
}


def _authorised(secret: str | None) -> bool:
    if not settings.telegram_webhook_secret:
        return False
    return secret == settings.telegram_webhook_secret


def _allowed(chat_id: int | None) -> bool:
    if chat_id is None:
        return False
    return chat_id in settings.allowed_chat_ids


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def webhook(
    request: Request,
    background: BackgroundTasks,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
    db: AsyncSession = Depends(get_session),
) -> dict:
    if not _authorised(x_telegram_bot_api_secret_token):
        # No detail: an unauthorised caller learns nothing.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorised")

    update = await request.json()
    update_id = update.get("update_id")
    if not isinstance(update_id, int):
        return {"ok": True}

    message = update.get("message") or update.get("edited_message") or {}
    callback = update.get("callback_query") or {}
    chat_id = (message.get("chat") or callback.get("message", {}).get("chat") or {}).get("id")
    text = message.get("text") or ""
    kind = "callback" if callback else ("text" if text else "other")

    if not _allowed(chat_id):
        log.warning("telegram.rejected_chat", chat_id=chat_id, update_id=update_id)
        return {"ok": True}

    row = TelegramUpdate(
        update_id=update_id,
        chat_id=chat_id,
        message_id=message.get("message_id") or callback.get("message", {}).get("message_id"),
        kind=kind,
        text=text[:4000] or None,
        payload=update,
    )
    db.add(row)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        log.info("telegram.duplicate_update", update_id=update_id)
        return {"ok": True}

    if callback:
        await _handle_callback(callback, db)
    elif text and settings.capture_sync:
        # no worker on this host: finish before the response, or the work is frozen
        await _handle_message_text(int(chat_id), text, message.get("message_id"))
    elif text:
        background.add_task(_handle_message_text, int(chat_id), text, message.get("message_id"))
    return {"ok": True}


async def _handle_callback(callback: dict, db: AsyncSession) -> None:
    data = callback.get("data") or ""
    callback_id = str(callback.get("id", ""))
    message = callback.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")

    if ":" not in data:
        await telegram.answer_callback(callback_id)
        return

    action, raw_id = data.split(":", 1)
    try:
        item_id = uuid.UUID(raw_id)
    except ValueError:
        await telegram.answer_callback(callback_id, "Unknown item")
        return

    user = (await db.scalars(select(User).limit(1))).first()
    if user is None:
        await telegram.answer_callback(callback_id, "Not configured")
        return

    try:
        item = await content_service.get_item(db, user.id, item_id)
    except content_service.ContentError:
        await telegram.answer_callback(callback_id, "Item not found")
        return

    key = action.lstrip("a")[:3]
    if key == "ret" or action == "aretry":
        item.processing = content_service.ProcessingState.pending
        item.processing_error = None
        await db.commit()
        if settings.capture_sync:
            await telegram.answer_callback(callback_id, "Retrying")
            await _capture_and_reply(int(chat_id), item.id)
            return
        await job_service.enqueue(
            db, kind=JobKind.capture, user_id=user.id, entity_type="content", entity_id=item.id
        )
        await telegram.answer_callback(callback_id, "Retrying")
        return

    if key == "urg":
        item.priority = Priority.urgent
        await db.commit()
        await telegram.answer_callback(callback_id, "Marked urgent")
        await _refresh_message(chat_id, message.get("message_id"), item, user.timezone)
        return

    stage = STAGE_BY_ACTION.get(key)
    if stage is not None:
        await content_service.move_stage(db, item, stage, changed_by="telegram")
        await telegram.answer_callback(callback_id, f"Moved to {stage.value}")
        await _refresh_message(chat_id, message.get("message_id"), item, user.timezone)
        return

    await telegram.answer_callback(callback_id)


async def _refresh_message(chat_id: int | None, message_id: int | None, item: ContentItem, tz: str) -> None:
    if not chat_id or not message_id:
        return
    text, markup = build_card(_to_card(item), timezone=tz)
    try:
        await telegram.edit_message(int(chat_id), int(message_id), text, reply_markup=markup)
    except telegram.TelegramError:
        pass


def _to_card(item: ContentItem) -> CardContent:
    return CardContent(
        id=str(item.id),
        title=item.title,
        platform=item.source_platform.value,
        creator=item.creator_name,
        duration_seconds=item.duration_seconds,
        tags=tuple((item.ai_meta or {}).get("tags", [])[:5]),
        summary=item.summary,
        stage=item.stage.value,
        priority=item.priority.value,
        due_at=item.due_at,
        source_url=item.source_url,
        processing_failed=item.processing.value == "failed",
    )


async def _handle_message_text(chat_id: int, text: str, message_id: int | None) -> None:
    """Runs after the webhook returns. Captures links, otherwise asks the agent."""
    urls = extract_urls(text)
    if not urls:
        await _converse(chat_id, text, message_id)
        return

    async with SessionLocal() as db:
        user = (await db.scalars(select(User).limit(1))).first()
        if user is None:
            return

        created: list[ContentItem] = []
        for url in urls[:3]:
            try:
                parse_url(url)
            except Exception:
                continue
            try:
                item = await content_service.create_item(db, user, url=url)
            except content_service.ContentError as exc:
                try:
                    await telegram.send_message(chat_id, f"⚠️ {exc.message}", reply_to=message_id)
                except telegram.TelegramError:
                    pass
                continue
            created.append(item)

        if not created:
            return

        try:
            await telegram.send_message(chat_id, "⏳ Saving…", reply_to=message_id)
        except telegram.TelegramError:
            pass

        for item in created:
            await _capture_and_reply(chat_id, item.id)


async def _capture_and_reply(chat_id: int, item_id: uuid.UUID) -> None:
    from app.jobs.capture import run_capture
    from app.models.job import ProcessingJob

    async with SessionLocal() as db:
        item = await db.get(ContentItem, item_id)
        if item is None:
            return
        job = ProcessingJob(
            kind=JobKind.capture,
            entity_type="content",
            entity_id=item_id,
            user_id=item.user_id,
            payload={},
        )
        try:
            await run_capture(db, job)
        except Exception as exc:
            log.warning("telegram.capture_error", error=str(exc)[:300])
        await db.refresh(item)
        user = await db.get(User, item.user_id)
        try:
            text, markup = build_card(_to_card(item), timezone=user.timezone if user else "Asia/Karachi")
            await telegram.send_message(chat_id, text, reply_markup=markup)
        except telegram.TelegramError as exc:
            log.warning("telegram.reply_failed", error=str(exc)[:200])


@router.post("/webhook/register")
async def register_webhook(context: AuthContext = Depends(get_auth_context)) -> dict:
    url = settings.telegram_public_webhook_url or f"{settings.app_base_url}/api/v1/telegram/webhook"
    result = await telegram.set_webhook(url, settings.telegram_webhook_secret)
    log.info("telegram.webhook_registered", url=url)
    return {"ok": result.get("ok", False), "url": url}


@router.get("/status")
async def status_endpoint() -> dict:
    """Never blocks the settings page: a blocked network reports unreachable in seconds."""
    base = {
        "configured": telegram.is_configured(),
        "allowed_chats": len(settings.allowed_chat_ids),
        "webhook_url": settings.telegram_public_webhook_url
        or f"{settings.app_base_url}/api/v1/telegram/webhook",
    }
    if not base["configured"]:
        return base

    try:
        me = await telegram.get_me(timeout=4)
    except telegram.TelegramError as exc:
        return {**base, "reachable": False, "error": str(exc)[:160]}
    except Exception as exc:  # timeout, DNS, proxy failure
        return {**base, "reachable": False, "error": f"{type(exc).__name__}: {exc}"[:160]}

    return {**base, "reachable": True, "bot": me.get("result", {}).get("username")}


async def _converse(chat_id: int, text: str, message_id: int | None) -> None:
    """Free text goes to the agent; its answer is logged with the turn."""
    async with SessionLocal() as db:
        user = (await db.scalars(select(User).limit(1))).first()
        if user is None:
            return

        history_rows = (
            await db.scalars(
                select(AIMessage)
                .where(AIMessage.chat_id == chat_id)
                .order_by(AIMessage.created_at.desc())
                .limit(8)
            )
        ).all()
        history = [
            {"role": row.role, "content": row.content}
            for row in reversed(history_rows)
            if row.role in {"user", "assistant"}
        ]

        db.add(AIMessage(chat_id=chat_id, role="user", content=text[:2000]))
        try:
            reply = await handle_message(
                db, user, text, history, chat_model=await chat_model_for(db, user.id)
            )
        except Exception as exc:
            log.warning("agent.failed", error=str(exc)[:300])
            reply = "The AI is unavailable right now. Send a link and I will still save it."
        db.add(AIMessage(chat_id=chat_id, role="assistant", content=reply[:4000], payload={}))
        await db.commit()

    try:
        await telegram.send_message(chat_id, telegram.format_outgoing(reply), reply_to=message_id)
    except telegram.TelegramError:
        pass
