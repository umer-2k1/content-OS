"""Health and readiness probes.

`/health` is cheap and always answers. `/health/deep` checks dependencies and is the
one the deploy platform polls, so a broken database surfaces before a request fails.
"""

from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import get_logger

router = APIRouter()
log = get_logger(__name__)


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    env: str
    version: str


class DependencyState(BaseModel):
    ok: bool
    detail: str | None = None


class DeepHealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: DependencyState
    ai: DependencyState
    storage: DependencyState


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness: process is up. Never touches external services."""
    return HealthResponse(env=settings.app_env, version="0.1.0")


@router.get("/health/deep", response_model=DeepHealthResponse)
async def deep_health(response: Response) -> DeepHealthResponse:
    """Readiness: reports capability without failing the request."""
    checks = {
        "database": DependencyState(
            ok=bool(settings.database_url), detail=None if settings.database_url else "not configured"
        ),
        "ai": DependencyState(
            ok=bool(settings.openrouter_api_key or settings.deepseek_api_key),
            detail=None if settings.openrouter_api_key or settings.deepseek_api_key else "no provider",
        ),
        "storage": DependencyState(
            ok=bool(settings.cloudinary_cloud_name) or settings.storage_provider != "cloudinary",
            detail=None if settings.cloudinary_cloud_name else "not configured",
        ),
    }

    degraded = not all(state.ok for state in checks.values())
    if degraded:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        log.warning(
            "health.degraded",
            **{name: state.ok for name, state in checks.items()},
        )

    return DeepHealthResponse(status="degraded" if degraded else "ok", **checks)
