"""Social accounts and per-destination publish state."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentItem, Platform
from app.models.publishing import ContentPublishTarget, PublishState, SocialAccount

router = APIRouter()


class AccountIn(BaseModel):
    platform: Platform
    handle: str = Field(min_length=1, max_length=120)
    display_name: str | None = None
    profile_url: str | None = None


class AccountOut(BaseModel):
    id: uuid.UUID
    platform: Platform
    handle: str
    display_name: str | None = None
    profile_url: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}


class TargetIn(BaseModel):
    social_account_id: uuid.UUID


class TargetPatch(BaseModel):
    state: PublishState
    published_at: datetime | None = None
    published_url: str | None = None
    scheduled_for: datetime | None = None
    notes: str | None = None


class TargetOut(BaseModel):
    id: uuid.UUID
    social_account_id: uuid.UUID
    state: PublishState
    published_at: datetime | None = None
    published_url: str | None = None
    scheduled_for: datetime | None = None
    account_platform: Platform
    account_handle: str


def _target_out(target: ContentPublishTarget) -> TargetOut:
    return TargetOut(
        id=target.id,
        social_account_id=target.social_account_id,
        state=target.state,
        published_at=target.published_at,
        published_url=target.published_url,
        scheduled_for=target.scheduled_for,
        account_platform=target.account.platform,
        account_handle=target.account.handle,
    )


@router.get("/accounts", response_model=list[AccountOut])
async def list_accounts(
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[AccountOut]:
    rows = (
        await db.scalars(
            select(SocialAccount)
            .where(SocialAccount.user_id == context.user.id)
            .order_by(SocialAccount.sort_order, SocialAccount.created_at)
        )
    ).all()
    return [AccountOut.model_validate(row) for row in rows]


@router.post("/accounts", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
async def create_account(
    payload: AccountIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> AccountOut:
    exists = (
        await db.scalars(
            select(SocialAccount).where(
                SocialAccount.user_id == context.user.id,
                SocialAccount.platform == payload.platform,
                SocialAccount.handle == payload.handle,
            )
        )
    ).first()
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "duplicate", "message": "That account already exists"}},
        )

    account = SocialAccount(user_id=context.user.id, **payload.model_dump())
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return AccountOut.model_validate(account)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    account = await db.get(SocialAccount, account_id)
    if account is None or account.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Account not found"}})
    await db.delete(account)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/content/{item_id}/targets", response_model=list[TargetOut])
async def list_targets(
    item_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[TargetOut]:
    item = await db.get(ContentItem, item_id)
    if item is None or item.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Content not found"}})
    rows = (
        await db.scalars(
            select(ContentPublishTarget).where(ContentPublishTarget.content_item_id == item_id)
        )
    ).all()
    return [_target_out(row) for row in rows]


@router.post("/content/{item_id}/targets", response_model=TargetOut, status_code=status.HTTP_201_CREATED)
async def attach_target(
    item_id: uuid.UUID,
    payload: TargetIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> TargetOut:
    item = await db.get(ContentItem, item_id)
    account = await db.get(SocialAccount, payload.social_account_id)
    if item is None or item.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Content not found"}})
    if account is None or account.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Account not found"}})

    existing = (
        await db.scalars(
            select(ContentPublishTarget).where(
                ContentPublishTarget.content_item_id == item_id,
                ContentPublishTarget.social_account_id == account.id,
            )
        )
    ).first()
    if existing:
        return _target_out(existing)

    target = ContentPublishTarget(content_item_id=item_id, social_account_id=account.id)
    db.add(target)
    await db.commit()
    await db.refresh(target)
    return _target_out(target)


@router.patch("/targets/{target_id}", response_model=TargetOut)
async def update_target(
    target_id: uuid.UUID,
    payload: TargetPatch,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> TargetOut:
    target = await db.get(ContentPublishTarget, target_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Target not found"}})
    item = await db.get(ContentItem, target.content_item_id)
    if item is None or item.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Target not found"}})

    target.state = payload.state
    if payload.state is PublishState.published:
        target.published_at = payload.published_at or datetime.now(UTC)
    else:
        target.published_at = payload.published_at
    target.published_url = payload.published_url
    target.scheduled_for = payload.scheduled_for
    target.notes = payload.notes
    await db.commit()
    await db.refresh(target)
    return _target_out(target)


@router.delete("/targets/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_target(
    target_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    target = await db.get(ContentPublishTarget, target_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Target not found"}})
    await db.delete(target)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
