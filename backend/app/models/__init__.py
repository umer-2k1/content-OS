"""Importing this package registers every table on the shared metadata.

Without this, a module that only imports one model cannot resolve a foreign key to a
table defined in another module, and the first flush fails at runtime.
"""

from app.models.ai_settings import AISettings
from app.models.app_config import AppConfig
from app.models.base import Base
from app.models.content import ContentItem, ContentStage, ContentStageEvent, Priority
from app.models.conversation import AIMessage
from app.models.creator import Creator, CreatorProfile
from app.models.hook import Hook
from app.models.job import JobKind, JobStatus, ProcessingJob
from app.models.music import ContentMusic, MusicTrack
from app.models.note import Note, NoteAttachment, NoteLink, Tag, TagLink
from app.models.publishing import ContentPublishTarget, PublishState, SocialAccount
from app.models.telegram import TelegramUpdate
from app.models.user import Session, User

__all__ = [
    "AIMessage",
    "AppConfig",
    "AISettings",
    "Base",
    "ContentItem",
    "ContentMusic",
    "ContentPublishTarget",
    "ContentStage",
    "ContentStageEvent",
    "Creator",
    "Hook",
    "CreatorProfile",
    "JobKind",
    "JobStatus",
    "MusicTrack",
    "Note",
    "NoteAttachment",
    "NoteLink",
    "Priority",
    "PublishState",
    "ProcessingJob",
    "Session",
    "SocialAccount",
    "Tag",
    "TagLink",
    "TelegramUpdate",
    "User",
]
