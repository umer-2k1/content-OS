"""AI configuration surface: provider health, live model catalogue, model choice."""

from __future__ import annotations

import time

import httpx
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.ai_settings import get_effective_models, save_models

router = APIRouter(prefix="/ai")

CACHE_TTL_SECONDS = 600
_cache: dict[str, tuple[float, list[dict]]] = {}


class AiSettingsIn(BaseModel):
    default_chat_model: str | None = None
    default_capture_model: str | None = None
    temperature: float | None = None


class AiStatus(BaseModel):
    providers: list[dict]
    default_chat_model: str
    default_capture_model: str
    catalogue_cached: bool


async def _fetch_models(provider: str) -> list[dict]:
    """Live catalogue, cached for ten minutes so the UI is cheap to open."""
    cached = _cache.get(provider)
    if cached and time.time() - cached[0] < CACHE_TTL_SECONDS:
        return cached[1]

    if provider == "openrouter" and settings.openrouter_api_key:
        url = f"{settings.openrouter_base_url.rstrip('/')}/models"
        headers = {"Authorization": f"Bearer {settings.openrouter_api_key}"}
    elif provider == "custom" and settings.custom_ai_base_url and settings.custom_ai_api_key:
        url = f"{settings.custom_ai_base_url.rstrip('/')}/models"
        headers = {
            "Authorization": f"Bearer {settings.custom_ai_api_key}",
            "x-opencode-session": settings.ai_session_id,
        }
    else:
        return []

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url, headers=headers)
        response.raise_for_status()
        payload = response.json().get("data", [])
    except httpx.HTTPError:
        return []

    models = []
    for entry in payload:
        pricing = entry.get("pricing") or {}
        try:
            prompt_price = float(pricing.get("prompt") or 0)
        except (TypeError, ValueError):
            prompt_price = 0.0
        supported = entry.get("supported_parameters") or []
        models.append(
            {
                "id": entry.get("id"),
                "name": entry.get("name") or entry.get("id"),
                "provider": provider,
                "context_length": entry.get("context_length"),
                "is_free": prompt_price == 0,
                "prompt_price_per_m": round(prompt_price * 1_000_000, 4),
                "completion_price_per_m": round(
                    float(pricing.get("completion") or 0) * 1_000_000, 4
                ),
                "supports_tools": "tools" in supported,
                "supports_vision": "vision" in supported,
            }
        )

    _cache[provider] = (time.time(), models)
    return models


@router.get("/status", response_model=AiStatus)
async def status_endpoint(
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> AiStatus:
    providers = [
        {"name": "openrouter", "configured": bool(settings.openrouter_api_key)},
        {"name": "deepseek", "configured": bool(settings.deepseek_api_key)},
        {"name": "custom", "configured": bool(settings.custom_ai_base_url and settings.custom_ai_api_key)},
    ]
    effective = await get_effective_models(db, context.user.id)
    return AiStatus(
        providers=providers,
        default_chat_model=effective.chat,
        default_capture_model=effective.capture,
        catalogue_cached="openrouter" in _cache,
    )


@router.get("/models")
async def list_models(
    q: str | None = Query(default=None, max_length=80),
    free_only: bool = False,
    tools_only: bool = False,
    limit: int = Query(default=60, ge=1, le=300),
    context: AuthContext = Depends(get_auth_context),
) -> dict:
    models = await _fetch_models("openrouter")
    if settings.custom_ai_base_url and settings.custom_ai_api_key:
        models = [*models, *(await _fetch_models("custom"))]
    if not models:
        return {"items": [], "total": 0, "note": "No provider is reachable. Check your API key."}

    filtered = models
    if q:
        needle = q.lower()
        filtered = [m for m in filtered if needle in (m["id"] or "").lower()]
    if free_only:
        filtered = [m for m in filtered if m["is_free"]]
    if tools_only:
        filtered = [m for m in filtered if m["supports_tools"]]

    return {"items": filtered[:limit], "total": len(filtered)}


class AiTestOut(BaseModel):
    ok: bool
    provider: str | None = None
    model: str | None = None
    reply: str | None = None
    error: str | None = None


@router.post("/test", response_model=AiTestOut)
async def test_provider(
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> AiTestOut:
    """One tiny completion, through the same chain the app uses."""
    from app.ai.client import AIUnavailable, complete

    try:
        result = await complete(prompt="Reply with the single word: ok", model=settings.default_chat_model, temperature=0)
    except AIUnavailable as exc:
        return AiTestOut(ok=False, error=str(exc)[:200])
    return AiTestOut(ok=True, provider=result.provider, model=result.model, reply=result.content[:80])


@router.post("/settings")
async def update_settings(
    payload: AiSettingsIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    """Persists the choice; capture and chat read it on the next call."""
    row = await save_models(
        db,
        context.user.id,
        chat_model=payload.default_chat_model,
        capture_model=payload.default_capture_model,
        temperature=payload.temperature,
    )
    effective = await get_effective_models(db, context.user.id)
    return {
        "saved": True,
        "default_chat_model": effective.chat,
        "default_capture_model": effective.capture,
        "temperature": float(row.temperature),
    }
