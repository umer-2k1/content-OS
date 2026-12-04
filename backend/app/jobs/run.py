"""One-shot job runner.

The worker process loops forever; this runs the queue to empty and exits, which is what
tests, scripts and cron-style invocations need.

Calling `run_once()` repeatedly from separate `asyncio.run()` calls reuses a connection
pool bound to the first, now-closed, event loop and fails with "attached to a different
loop". Draining inside one loop and disposing the engine is the correct shape.
"""

from __future__ import annotations

import asyncio

from app.core.db import engine
from app.core.logging import configure_logging, get_logger
from app.jobs.worker import run_once

log = get_logger(__name__)


async def drain(limit: int = 100) -> int:
    """Processes queued jobs until the queue is empty or the limit is reached."""
    processed = 0
    for _ in range(limit):
        if not await run_once():
            break
        processed += 1
    await engine.dispose()
    return processed


def main() -> None:
    configure_logging()
    processed = asyncio.run(drain())
    log.info("jobs.drained", processed=processed)


if __name__ == "__main__":
    main()
