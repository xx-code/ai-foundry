from __future__ import annotations

import asyncio

# Dispatcher/worker scheduling is intentionally minimal for now.
# A future implementation will claim due triggers and enqueue runs.


async def dispatcher_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=20)
        except asyncio.TimeoutError:
            # Placeholder: poll/claim due triggers here.
            continue
