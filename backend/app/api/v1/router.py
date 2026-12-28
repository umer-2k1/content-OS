"""v1 API router. One include per domain as each phase lands."""

from fastapi import APIRouter

from app.api.v1 import (
    accounts,
    ai,
    analytics,
    auth,
    content,
    health,
    hooks,
    library,
    pipeline,
    search,
    telegram,
    views,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(content.router, tags=["content"])
api_router.include_router(telegram.router, tags=["telegram"])
api_router.include_router(pipeline.router, tags=["pipeline"])
api_router.include_router(accounts.router, tags=["accounts"])
api_router.include_router(library.router, tags=["library"])
api_router.include_router(hooks.router, tags=["hooks"])
api_router.include_router(search.router, tags=["search"])
api_router.include_router(views.router, tags=["views"])
api_router.include_router(ai.router, tags=["ai"])
api_router.include_router(analytics.router, tags=["analytics"])
