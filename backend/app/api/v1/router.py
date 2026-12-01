"""v1 API router. One include per domain as each phase lands."""

from fastapi import APIRouter

from app.api.v1 import health

api_router = APIRouter()
api_router.include_router(health.router, tags=["system"])
