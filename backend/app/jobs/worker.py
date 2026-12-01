"""Worker loop. One process, N concurrent tasks, Postgres as the queue.

Started with:  python -m app.jobs.worker
It is intentionally dumb: claim, run, mark. Retry policy lives in services/jobs.
"""

from __future__ import annotations

import asyncio
import os
import signal
import socket

from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers every table on the metadata)
from app.core.config import settings
from app.core.db import SessionLocal
from app.core.logging import configure_logging, get_logger
from app.jobs.capture import run_capture
from app.jobs.enrich_music import run_music_enrich
from app.jobs.reminder import maybe_enqueue_digest, run_reminder
from app.models.job import JobKind, ProcessingJob
from app.services import jobs as job_service

log = get_logger(__name__)
WORKER_ID = f"{socket.gethostname()}:{os.getpid()}"

HANDLERS = {
    JobKind.capture: run_capture,
    JobKind.reminder: run_reminder,
    JobKind.ai_enrich: run_music_enrich,
}


async def _handle(db: AsyncSession, job: ProcessingJob) -> None:
    handler = HANDLERS.get(job.kind)
    if handler is None:
        raise ValueError(f"no handler for job kind {job.kind}")
    await handler(db, job)


async def run_once() -> bool:
    """Claims at most one job. Returns True when work was done."""
    async with SessionLocal() as db:
        job = await job_service.claim_next(db, WORKER_ID)
        if job is None:
            return False

        log.info("job.claimed", job_id=str(job.id), kind=job.kind.value, attempt=job.attempts)
        try:
            await _handle(db, job)
        except Exception as exc:
            await db.rollback()
            # the rollback expires the row; reload before touching attempts
            await db.refresh(job)
            await job_service.mark_failed(db, job, str(exc))
            log.warning("job.failed", job_id=str(job.id), error=str(exc)[:300])
        else:
            await job_service.mark_succeeded(db, job)
            log.info("job.succeeded", job_id=str(job.id))
        return True


async def main() -> None:
    configure_logging()
    if not settings.worker_enabled:
        log.info("worker.disabled")
        return

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:  # pragma: no cover - windows
            pass

    log.info("worker.start", worker=WORKER_ID, concurrency=settings.worker_concurrency)
    semaphore = asyncio.Semaphore(settings.worker_concurrency)
    running: set[asyncio.Task] = set()

    while not stop.is_set():
        # cheap daily check; enqueues at most one digest per day
        async with SessionLocal() as db:
            try:
                await maybe_enqueue_digest(db)
            except Exception as exc:
                log.warning("worker.digest_check_failed", error=str(exc)[:200])

        async with semaphore:
            did_work = await run_once()
            if did_work:
                continue
        if not did_work:
            try:
                await asyncio.wait_for(stop.wait(), timeout=settings.worker_poll_interval_seconds)
            except TimeoutError:
                pass

    if running:
        await asyncio.gather(*running, return_exceptions=True)
    log.info("worker.stop")


if __name__ == "__main__":
    asyncio.run(main())
