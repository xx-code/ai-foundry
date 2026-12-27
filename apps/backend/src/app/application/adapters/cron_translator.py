from datetime import datetime
from typing import Protocol


class CronTranslator(Protocol):
    def next_run(self, cron_expr: str, base: datetime) -> datetime:
        """Return the next run datetime for a cron expression from base."""
        ...
