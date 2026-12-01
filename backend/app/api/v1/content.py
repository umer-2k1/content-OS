"""Content routes: the library API."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.models.content import ContentStage, Priority
from app.models.job import JobKind
from app.schemas.content import (
    ContentCreate,
    ContentDetail,
    ContentList,
    ContentOut,
    ContentPatch,
    StageCounts,
    StageMove,
)
from app.services import content as content_service
from app.services import jobs as job_service
from app.services.content import ContentError

router = APIRouter(prefix="/content")


def _http_error(exc: ContentError) -> HTTPException:
    status_code = status.HTTP_404_NOT_FOUND if exc.code == "not_found" else status.HTTP_409_CONFLICT
    if exc.code in {"invalid_field", "invalid_cursor"}:
        status_code = status.HTTP_400_BAD_REQUEST
    return HTTPException(
        status_code=status_code, detail={"error": {"code": exc.code, "message": exc.message}}
    )


@router.get("", response_model=ContentList)
async def list_content(
    response: Response,
    stages: list[ContentStage] | None = Query(default=None),
    priorities: list[Priority] | None = Query(default=None),
    platform: str | None = None,
    q: str | None = Query(default=None, max_length=200),
    include_archived: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentList:
    items, next_cursor = await content_service.list_items(
        db,
        context.user.id,
        stages=stages,
        priorities=priorities,
        platform=platform,
        search=q,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    )
    return ContentList(
        items=[ContentOut.model_validate(item) for item in items], next_cursor=next_cursor
    )


@router.get("/stats", response_model=StageCounts)
async def stats(
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> StageCounts:
    counts = await content_service.stage_counts(db, context.user.id)
    return StageCounts(counts=counts, total=sum(counts.values()))


@router.post("", response_model=ContentOut, status_code=status.HTTP_201_CREATED)
async def create_content(
    payload: ContentCreate,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentOut:
    try:
        item = await content_service.create_item(
            db,
            context.user,
            url=payload.url,
            title=payload.title,
            notes=payload.notes,
            why_saved=payload.why_saved,
            stage=payload.stage,
            priority=payload.priority,
        )
    except ContentError as exc:
        raise _http_error(exc) from exc
    except Exception as exc:  # parse failures from the url layer
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "invalid_url", "message": str(exc)}},
        ) from exc
    await job_service.enqueue(
        db, kind=JobKind.capture, user_id=context.user.id, entity_type="content",
        entity_id=item.id,
    )
    return ContentOut.model_validate(item)


@router.post("/{item_id}/capture", response_model=ContentOut)
async def recapture(
    item_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentOut:
    """Re-runs scraping and enrichment for one card (retry after a failure)."""
    try:
        item = await content_service.get_item(db, context.user.id, item_id)
    except ContentError as exc:
        raise _http_error(exc) from exc
    item.processing = content_service.ProcessingState.pending
    item.processing_error = None
    await db.commit()
    await job_service.enqueue(
        db, kind=JobKind.capture, user_id=context.user.id, entity_type="content",
        entity_id=item.id, max_attempts=2,
    )
    return ContentOut.model_validate(item)


@router.get("/{item_id}", response_model=ContentDetail)
async def get_content(
    item_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentDetail:
    try:
        item = await content_service.get_item(db, context.user.id, item_id)
    except ContentError as exc:
        raise _http_error(exc) from exc
    return ContentDetail.model_validate(item)


@router.patch("/{item_id}", response_model=ContentOut)
async def patch_content(
    item_id: uuid.UUID,
    payload: ContentPatch,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentOut:
    try:
        item = await content_service.get_item(db, context.user.id, item_id)
        item = await content_service.update_item(db, item, payload.to_patch())
    except ContentError as exc:
        raise _http_error(exc) from exc
    return ContentOut.model_validate(item)


@router.post("/{item_id}/stage", response_model=ContentOut)
async def move_stage(
    item_id: uuid.UUID,
    payload: StageMove,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentOut:
    try:
        item = await content_service.get_item(db, context.user.id, item_id)
        item = await content_service.move_stage(
            db, item, payload.to_stage, changed_by="owner", reason=payload.reason
        )
    except ContentError as exc:
        raise _http_error(exc) from exc
    return ContentOut.model_validate(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_content(
    item_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    try:
        item = await content_service.get_item(db, context.user.id, item_id)
    except ContentError as exc:
        raise _http_error(exc) from exc
    await content_service.soft_delete(db, item)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{item_id}/restore", response_model=ContentOut)
async def restore_content(
    item_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> ContentOut:
    try:
        item = await content_service.restore(db, context.user.id, item_id)
    except ContentError as exc:
        raise _http_error(exc) from exc
    return ContentOut.model_validate(item)
