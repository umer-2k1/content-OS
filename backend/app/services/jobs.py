"""Job queue operations. Claiming is atomic, so two workers never take the same row."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import JobKind, JobStatus, ProcessingJob

CLAIM_TIMEOUT_MINUTES = 15


async def enqueue(
    db: AsyncSession,
    *,
    kind: JobKind,
    user_id: uuid.UUID | None,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    payload: dict | None = None,
    run_after: datetime | None = None,
    max_attempts: int = 3,
    commit: bool = True,
) -> ProcessingJob:
    job = ProcessingJob(
        kind=kind,
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        payload=payload or {},
        run_after=run_after or datetime.now(UTC),
        max_attempts=max_attempts,
        status=JobStatus.queued,
    )
    db.add(job)
    if commit:
        await db.commit()
        await db.refresh(job)
    else:
        await db.flush()
    return job


async def claim_next(db: AsyncSession, worker_id: str) -> ProcessingJob | None:
    """Atomic claim.

    SKIP LOCKED means N workers can run without coordination. A stale lock (worker died)
    is reclaimed after CLAIM_TIMEOUT_MINUTES.
    """
    now = datetime.now(UTC)
    stale_before = now - timedelta(minutes=CLAIM_TIMEOUT_MINUTES)

    candidate = (
        await db.execute(
            select(ProcessingJob.id)
            .where(
                ((ProcessingJob.status == JobStatus.queued) & (ProcessingJob.run_after <= now))
                | ((ProcessingJob.status == JobStatus.running) & (ProcessingJob.locked_at < stale_before))
            )
            .order_by(ProcessingJob.run_after)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
    ).scalar_one_or_none()

    if candidate is None:
        await db.commit()
        return None

    await db.execute(
        update(ProcessingJob)
        .where(ProcessingJob.id == candidate)
        .values(
            status=JobStatus.running,
            locked_at=now,
            locked_by=worker_id,
            attempts=ProcessingJob.attempts + 1,
            updated_at=now,
        )
    )
    await db.commit()
    return await db.get(ProcessingJob, candidate)


async def mark_succeeded(db: AsyncSession, job: ProcessingJob) -> None:
    job.status = JobStatus.succeeded
    job.last_error = None
    job.locked_at = None
    await db.commit()


async def mark_failed(db: AsyncSession, job: ProcessingJob, error: str) -> None:
    """Backs off exponentially, then gives up permanently rather than looping forever."""
    job.last_error = error[:2000]
    job.locked_at = None
    if job.attempts >= job.max_attempts:
        job.status = JobStatus.dead
    else:
        job.status = JobStatus.queued
        delay = min(300, 5 * (2 ** (job.attempts - 1)))
        job.run_after = datetime.now(UTC) + timedelta(seconds=delay)
    await db.commit()


async def queue_length(db: AsyncSession) -> dict[str, int]:
    rows = (await db.execute(select(ProcessingJob.status, ProcessingJob.id))).all()
    counts: dict[str, int] = {status.value: 0 for status in JobStatus}
    for status, _ in rows:
        counts[status.value if hasattr(status, "value") else str(status)] += 1
    return counts
