from __future__ import annotations

import asyncio
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.infra.workers import claim_and_enqueue_due_triggers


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
        finally:
            session.close()

        if claimed > 0:
            continue

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=idle_sleep_seconds)
        except asyncio.TimeoutError:
            pass
