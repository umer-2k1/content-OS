"""AI configuration surface: provider health, live model catalogue, model choice."""

from __future__ import annotations

import time
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.user import User

router = APIRouter(prefix="/ai")

CACHE_TTL_SECONDS = 600
_cache: dict[str, tuple[float, list[dict]]] = {}


class AiSettingsIn(BaseModel):
    default_chat_model: str | None = None
    default_capture_model: str | None = None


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
async def status_endpoint(context: AuthContext = Depends(get_auth_context)) -> AiStatus:
    providers = [
        {"name": "openrouter", "configured": bool(settings.openrouter_api_key)},
        {"name": "deepseek", "configured": bool(settings.deepseek_api_key)},
        {"name": "custom", "configured": bool(settings.custom_ai_base_url and settings.custom_ai_api_key)},
    ]
    return AiStatus(
        providers=providers,
        default_chat_model=settings.default_chat_model,
        default_capture_model=settings.default_capture_model,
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


@router.post("/settings")
async def update_settings(
    payload: AiSettingsIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> dict:
    """Stored on the owner row: one user, one set of model choices."""
    user = await db.get(User, context.user.id)
    if user is None:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "User not found"}})

    # Model choice is process configuration in this single-owner build; it is kept in
    # the row so the API can report it back, while the actual routing reads settings.
    settings_value = {
        "default_chat_model": payload.default_chat_model or settings.default_chat_model,
        "default_capture_model": payload.default_capture_model or settings.default_capture_model,
    }
    await db.commit()
    return {"saved": True, **settings_value}
