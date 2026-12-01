"""Importing this package registers every table on the shared metadata.

Without this, a module that only imports one model cannot resolve a foreign key to a
table defined in another module, and the first flush fails at runtime.
"""

from app.models.base import Base
from app.models.content import ContentItem, ContentStage, ContentStageEvent, Priority
from app.models.job import JobKind, JobStatus, ProcessingJob
from app.models.telegram import TelegramUpdate
from app.models.user import Session, User

__all__ = [
    "Base",
    "ContentItem",
    "ContentStage",
    "ContentStageEvent",
    "JobKind",
    "JobStatus",
    "Priority",
    "ProcessingJob",
    "Session",
    "TelegramUpdate",
    "User",
]
