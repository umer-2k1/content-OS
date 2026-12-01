"""Content request and response schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, field_validator

from app.models.content import ContentStage, Platform, Priority, ProcessingState, SourceKind


class ContentCreate(BaseModel):
    url: str = Field(min_length=4, max_length=2048)
    title: str | None = Field(default=None, max_length=300)
    notes: str | None = None
    why_saved: str | None = None
    stage: ContentStage = ContentStage.idea
    priority: Priority = Priority.medium

    @field_validator("url")
    @classmethod
    def _looks_like_url(cls, value: str) -> str:
        if "." not in value:
            raise ValueError("That does not look like a link")
        return value.strip()


class ContentPatch(BaseModel):
    """Only fields the owner may edit by hand."""

    title: str | None = Field(default=None, max_length=300)
    notes: str | None = None
    why_saved: str | None = None
    due_at: datetime | None = None
    scheduled_for: datetime | None = None
    priority: Priority | None = None
    summary: str | None = None
    hook: str | None = None
    concept: str | None = None
    adaptation: str | None = None

    def to_patch(self) -> dict:
        return self.model_dump(exclude_unset=True, exclude_none=False)


class StageMove(BaseModel):
    to_stage: ContentStage
    reason: str | None = Field(default=None, max_length=200)


class StageEventOut(BaseModel):
    id: uuid.UUID
    from_stage: ContentStage | None = None
    to_stage: ContentStage
    changed_by: str
    reason: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ContentOut(BaseModel):
    id: uuid.UUID
    slug: str | None = None
    title: str
    source_platform: Platform
    source_kind: SourceKind
    source_url: str
    source_media_id: str | None = None
    creator_name: str | None = None
    caption: str | None = None
    thumbnail_url: str | None = None
    duration_seconds: int | None = None
    posted_at: datetime | None = None
    summary: str | None = None
    hook: str | None = None
    concept: str | None = None
    adaptation: str | None = None
    stage: ContentStage
    priority: Priority
    processing: ProcessingState
    processing_error: str | None = None
    due_at: datetime | None = None
    scheduled_for: datetime | None = None
    notes: str | None = None
    why_saved: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ContentDetail(ContentOut):
    stage_events: list[StageEventOut] = []
    ai_meta: dict = {}


class ContentList(BaseModel):
    items: list[ContentOut]
    next_cursor: str | None = None


class StageCounts(BaseModel):
    counts: dict[str, int]
    total: int
