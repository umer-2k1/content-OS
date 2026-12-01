"""v1 API router. One include per domain as each phase lands."""

from fastapi import APIRouter

from app.api.v1 import auth, content, health, telegram

api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(content.router, tags=["content"])
api_router.include_router(telegram.router, tags=["telegram"])
