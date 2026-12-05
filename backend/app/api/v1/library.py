"""Music library, creators library and notes. Three small CRUD surfaces."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.core.deps import AuthContext, get_auth_context
from app.integrations.storage import cloudinary
from app.models.content import Platform
from app.models.creator import Creator, CreatorProfile
from app.models.job import JobKind
from app.models.music import MusicTrack
from app.models.note import Note, NoteAttachment, NoteLink
from app.services import jobs as job_service
from app.services.music_taxonomy import CATEGORIES, normalise
from app.services.urls import parse_url

router = APIRouter()


# ── music ────────────────────────────────────────────────────────────────────
class TrackIn(BaseModel):
    url: str | None = None
    title: str | None = Field(default=None, max_length=200)
    artist: str | None = Field(default=None, max_length=200)
    genre: str | None = None
    mood: str | None = None
    usage_notes: str | None = None


class TrackPatch(BaseModel):
    title: str | None = None
    artist: str | None = None
    genre: str | None = None
    mood: str | None = None
    usage_notes: str | None = None
    is_favorite: bool | None = None
    personal_rating: int | None = Field(default=None, ge=1, le=5)


class TrackOut(BaseModel):
    id: uuid.UUID
    title: str
    artist: str | None = None
    source_url: str | None = None
    genre: str | None = None
    mood: str | None = None
    artwork_url: str | None = None
    usage_notes: str | None = None
    is_favorite: bool
    personal_rating: int | None = None

    model_config = {"from_attributes": True}


class CategoryOut(BaseModel):
    slug: str
    label: str
    description: str
    examples: str
    count: int = 0


@router.get("/music/categories", response_model=list[CategoryOut])
async def list_categories(
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[CategoryOut]:
    """The category list, with how many tracks each one holds."""
    rows = (
        await db.scalars(
            select(MusicTrack.genre).where(
                MusicTrack.user_id == context.user.id, MusicTrack.deleted_at.is_(None)
            )
        )
    ).all()
    counts: dict[str, int] = {}
    for genre in rows:
        slug = normalise(genre)
        if slug:
            counts[slug] = counts.get(slug, 0) + 1

    return [
        CategoryOut(
            slug=category.slug,
            label=category.label,
            description=category.description,
            examples=category.examples,
            count=counts.get(category.slug, 0),
        )
        for category in CATEGORIES
    ]


@router.get("/music", response_model=list[TrackOut])
async def list_tracks(
    q: str | None = Query(default=None, max_length=120),
    mood: str | None = None,
    category: str | None = None,
    favorite: bool | None = None,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[TrackOut]:
    stmt = select(MusicTrack).where(
        MusicTrack.user_id == context.user.id, MusicTrack.deleted_at.is_(None)
    )
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(MusicTrack.title.ilike(pattern), MusicTrack.artist.ilike(pattern)))
    if mood:
        stmt = stmt.where(MusicTrack.mood == mood)
    if category:
        slug = normalise(category) or category
        stmt = stmt.where(MusicTrack.genre == slug)
    if favorite is not None:
        stmt = stmt.where(MusicTrack.is_favorite == favorite)
    rows = (await db.scalars(stmt.order_by(MusicTrack.created_at.desc()))).all()
    return [TrackOut.model_validate(row) for row in rows]


@router.post("/music", response_model=TrackOut, status_code=status.HTTP_201_CREATED)
async def create_track(
    payload: TrackIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> TrackOut:
    title = payload.title
    platform = Platform.other
    normalized = None
    if payload.url:
        try:
            parsed = parse_url(payload.url)
            normalized = parsed.normalized
            platform = parsed.platform
        except Exception:
            normalized = payload.url
    if not title and not payload.url:
        raise HTTPException(status_code=422, detail={"error": {"code": "validation_error", "message": "Need a title or a link"}})

    track = MusicTrack(
        user_id=context.user.id,
        title=(title or "Untitled track")[:200],
        artist=payload.artist,
        genre=normalise(payload.genre) or payload.genre,
        mood=payload.mood,
        usage_notes=payload.usage_notes,
        source_url=payload.url,
        source_url_normalized=normalized,
        source_platform=platform.value,
        ai_state="pending",
    )
    db.add(track)
    await db.commit()
    await db.refresh(track)
    return TrackOut.model_validate(track)


@router.patch("/music/{track_id}", response_model=TrackOut)
async def patch_track(
    track_id: uuid.UUID,
    payload: TrackPatch,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> TrackOut:
    track = await db.get(MusicTrack, track_id)
    if track is None or track.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Track not found"}})
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(track, field, value)
    await db.commit()
    await db.refresh(track)
    return TrackOut.model_validate(track)


@router.post("/music/{track_id}/enrich", response_model=TrackOut)
async def enrich_track(
    track_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> TrackOut:
    """Queues AI identification. The row is returned immediately, still unenriched."""
    track = await db.get(MusicTrack, track_id)
    if track is None or track.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Track not found"}})
    track.ai_state = "pending"
    await db.commit()
    await job_service.enqueue(
        db, kind=JobKind.ai_enrich, user_id=context.user.id, entity_type="music", entity_id=track.id
    )
    await db.refresh(track)
    return TrackOut.model_validate(track)


@router.delete("/music/{track_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_track(
    track_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    track = await db.get(MusicTrack, track_id)
    if track is None or track.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Track not found"}})
    track.deleted_at = datetime.now(UTC)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── creators ─────────────────────────────────────────────────────────────────
class ProfileIn(BaseModel):
    platform: Platform
    handle: str
    profile_url: str


class ProfileOut(BaseModel):
    id: uuid.UUID
    platform: Platform
    handle: str
    profile_url: str

    model_config = {"from_attributes": True}


class CreatorIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    bio: str | None = None
    niche: str | None = None
    notes: str | None = None
    profiles: list[ProfileIn] = []


class CreatorOut(BaseModel):
    id: uuid.UUID
    name: str
    bio: str | None = None
    niche: str | None = None
    notes: str | None = None
    avatar_url: str | None = None
    profiles: list[ProfileOut] = []

    model_config = {"from_attributes": True}


@router.get("/creators", response_model=list[CreatorOut])
async def list_creators(
    q: str | None = Query(default=None, max_length=120),
    platform: Platform | None = None,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[CreatorOut]:
    stmt = select(Creator).where(Creator.user_id == context.user.id, Creator.deleted_at.is_(None))
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(Creator.name.ilike(pattern), Creator.niche.ilike(pattern)))
    rows = (await db.scalars(stmt.order_by(Creator.name))).all()
    result = [CreatorOut.model_validate(row) for row in rows]
    if platform:
        result = [
            creator for creator in result if any(p.platform == platform for p in creator.profiles)
        ]
    return result


@router.post("/creators", response_model=CreatorOut, status_code=status.HTTP_201_CREATED)
async def create_creator(
    payload: CreatorIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> CreatorOut:
    creator = Creator(
        user_id=context.user.id,
        name=payload.name,
        bio=payload.bio,
        niche=payload.niche,
        notes=payload.notes,
    )
    for profile in payload.profiles:
        creator.profiles.append(
            CreatorProfile(
                platform=profile.platform.value,
                handle=profile.handle,
                profile_url=profile.profile_url,
            )
        )
    db.add(creator)
    await db.commit()
    await db.refresh(creator)
    return CreatorOut.model_validate(creator)


@router.delete("/creators/{creator_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_creator(
    creator_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    creator = await db.get(Creator, creator_id)
    if creator is None or creator.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Creator not found"}})
    creator.deleted_at = datetime.now(UTC)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── notes ────────────────────────────────────────────────────────────────────
class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    body_md: str = ""
    body_html: str | None = None
    category: str | None = None
    content_item_ids: list[uuid.UUID] = []


class NotePatch(BaseModel):
    title: str | None = None
    body_md: str | None = None
    body_html: str | None = None
    category: str | None = None
    is_pinned: bool | None = None


class NoteOut(BaseModel):
    id: uuid.UUID
    title: str
    body_md: str
    body_html: str | None = None
    category: str | None = None
    is_pinned: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


@router.get("/notes", response_model=list[NoteOut])
async def list_notes(
    q: str | None = Query(default=None, max_length=120),
    category: str | None = None,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[NoteOut]:
    stmt = select(Note).where(Note.user_id == context.user.id, Note.deleted_at.is_(None))
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(or_(Note.title.ilike(pattern), Note.body_md.ilike(pattern)))
    if category:
        stmt = stmt.where(Note.category == category)
    rows = (
        await db.scalars(stmt.order_by(Note.is_pinned.desc(), Note.updated_at.desc()))
    ).all()
    return [NoteOut.model_validate(row) for row in rows]


@router.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
async def create_note(
    payload: NoteIn,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> NoteOut:
    note = Note(
        user_id=context.user.id,
        title=payload.title,
        body_md=payload.body_md,
        body_html=payload.body_html,
        category=payload.category,
    )
    db.add(note)
    await db.flush()
    for item_id in payload.content_item_ids:
        db.add(NoteLink(note_id=note.id, content_item_id=item_id))
    await db.commit()
    await db.refresh(note)
    return NoteOut.model_validate(note)


class AttachmentOut(BaseModel):
    id: uuid.UUID
    url: str
    file_name: str
    mime_type: str | None = None
    size_bytes: int | None = None

    model_config = {"from_attributes": True}


@router.get("/notes/{note_id}/attachments", response_model=list[AttachmentOut])
async def list_attachments(
    note_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> list[AttachmentOut]:
    note = await db.get(Note, note_id)
    if note is None or note.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Note not found"}})
    return [AttachmentOut.model_validate(item) for item in note.attachments]


@router.post("/notes/{note_id}/attachments", response_model=AttachmentOut, status_code=201)
async def upload_attachment(
    note_id: uuid.UUID,
    file: UploadFile = File(...),
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> AttachmentOut:
    """Stores the file in Cloudinary and keeps only its URL and metadata rows."""
    note = await db.get(Note, note_id)
    if note is None or note.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Note not found"}})

    data = await file.read()
    if not data:
        raise HTTPException(status_code=422, detail={"error": {"code": "validation_error", "message": "Empty file"}})

    try:
        stored = await cloudinary.upload_bytes(
            data,
            filename=file.filename or "attachment",
            content_type=file.content_type or "application/octet-stream",
            folder=f"{settings.cloudinary_folder}/notes/{note_id}",
        )
    except cloudinary.StorageError as exc:
        raise HTTPException(
            status_code=502,
            detail={"error": {"code": "storage_failed", "message": str(exc)[:200]}},
        ) from exc

    attachment = NoteAttachment(
        note_id=note_id,
        storage_key=stored.public_id,
        url=stored.url,
        file_name=(file.filename or "attachment")[:240],
        mime_type=file.content_type,
        size_bytes=len(data),
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return AttachmentOut.model_validate(attachment)


@router.delete("/notes/{note_id}/attachments/{attachment_id}", status_code=204)
async def delete_attachment(
    note_id: uuid.UUID,
    attachment_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    attachment = await db.get(NoteAttachment, attachment_id)
    if attachment is None or attachment.note_id != note_id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Attachment not found"}})
    await cloudinary.delete_asset(attachment.storage_key)
    await db.delete(attachment)
    await db.commit()
    return Response(status_code=204)


@router.patch("/notes/{note_id}", response_model=NoteOut)
async def patch_note(
    note_id: uuid.UUID,
    payload: NotePatch,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> NoteOut:
    note = await db.get(Note, note_id)
    if note is None or note.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Note not found"}})
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, field, value)
    await db.commit()
    await db.refresh(note)
    return NoteOut.model_validate(note)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: uuid.UUID,
    context: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_session),
) -> Response:
    note = await db.get(Note, note_id)
    if note is None or note.user_id != context.user.id:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Note not found"}})
    note.deleted_at = datetime.now(UTC)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
