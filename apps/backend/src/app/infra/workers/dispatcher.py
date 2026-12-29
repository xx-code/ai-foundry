from __future__ import annotations

import asyncio
import logging
import os
import signal
import socket

from collections.abc import Callable
from sqlalchemy.orm import Session

from app.infra.workers.trigger_scheduler import claim_and_enqueue_due_triggers

logger = logging.getLogger("app.infra.dispatcher")


async def dispatcher_loop(
    stop_event: asyncio.Event,
    session_factory: Callable[[], Session],
    worker_id: str = "dispatcher",
    limit: int = 50,
    idle_sleep_seconds: float = 20.0,
) -> None:
    """
    Adaptive loop:
    - claim/enqueue due triggers
    - if backlog was claimed, loop immediately
    - if none claimed, sleep before next poll
    """
    while not stop_event.is_set():
        claimed = 0
        session = session_factory()
        try:
            claimed = claim_and_enqueue_due_triggers(session, worker_id=worker_id, limit=limit)
            session.commit()
        except Exception:
            session.rollback()
            logger.exception("Could not dispatch due triggers")
        finally:
            session.close()

        if claimed > 0:
            continue

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=idle_sleep_seconds)
        except asyncio.TimeoutError:
            pass


async def _main() -> None:
    from app.api.dependencies import get_database
    from app.infra.config import get_settings
    from app.infra.logging import configure_logging

    configure_logging()

    database_url = get_settings().database_url
    if not database_url:
        raise RuntimeError("DATABASE_URL must be set to run the trigger dispatcher")
    if not database_url.startswith("postgresql"):
        raise RuntimeError("The trigger dispatcher requires PostgreSQL for SKIP LOCKED claims")

    database = get_database()
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except (NotImplementedError, RuntimeError):
            signal.signal(sig, lambda *_: loop.call_soon_threadsafe(stop_event.set))

    worker_id = os.getenv("WORKER_ID") or f"{socket.gethostname()}-{os.getpid()}"
    try:
        await dispatcher_loop(
            stop_event=stop_event,
            session_factory=database.session_factory,
            worker_id=worker_id,
        )
    finally:
        database.dispose()


if __name__ == "__main__":
    asyncio.run(_main())
