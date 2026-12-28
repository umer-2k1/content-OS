"""Hooks API: the hook library."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.hook import Hook

router = APIRouter(prefix="/hooks")


class HookIn(BaseModel):
    text: str = Field(min_length=2, max_length=400)
    style: str | None = Field(default=None, max_length=40)
    source_content_id: uuid.UUID | None = None
    source_label: str | None = Field(default=None, max_length=200)
    notes: str | None = None
    is_favorite: bool = False


class HookPatch(BaseModel):
    text: str | None = None
    style: str | None = None
    notes: str | None = None
    is_favorite: bool | None = None


class HookOut(BaseModel):
    id: uuid.UUID
    text: str
    style: str | None = None
    source_content_id: uuid.UUID | None = None
    source_label: str | None = None
    notes: str | None = None
    is_favorite: bool
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[HookOut])
async def list_hooks(
    q: str | None = Query(default=None, max_length=120),
    style: str | None = None,
    favorite: bool | None = None,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[HookOut]:
    stmt = select(Hook).where(Hook.user_id == context.user.id, Hook.deleted_at.is_(None))
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(Hook.text.ilike(pattern), Hook.notes.ilike(pattern)))
    if style:
        stmt = stmt.where(Hook.style == style)
    if favorite is not None:
        stmt = stmt.where(Hook.is_favorite == favorite)
    rows = (await db.scalars(stmt.order_by(Hook.is_favorite.desc(), Hook.created_at.desc()))).all()
    return [HookOut.model_validate(row) for row in rows]


@router.post("", response_model=HookOut, status_code=status.HTTP_201_CREATED)
async def create_hook(
    payload: HookIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> HookOut:
    hook = Hook(user_id=context.user.id, **payload.model_dump())
    db.add(hook)
    await db.commit()
    await db.refresh(hook)
    return HookOut.model_validate(hook)


@router.patch("/{hook_id}", response_model=HookOut)
async def patch_hook(
    hook_id: uuid.UUID,
    payload: HookPatch,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> HookOut:
    hook = await db.get(Hook, hook_id)
    if hook is None or hook.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Hook not found"}})
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(hook, field, value)
    await db.commit()
    await db.refresh(hook)
    return HookOut.model_validate(hook)


@router.delete("/{hook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_hook(
    hook_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    hook = await db.get(Hook, hook_id)
    if hook is None or hook.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Hook not found"}})
    hook.deleted_at = datetime.now(UTC)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
