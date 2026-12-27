from datetime import datetime

from croniter import croniter

from app.application.adapters.cron_translator import CronTranslator


class CroniterCronTranslator(CronTranslator):
    def next_run(self, cron_expr: str, base: datetime) -> datetime:
        if not croniter.is_valid(cron_expr):
            raise ValueError(f"Invalid cron expression: {cron_expr}")
        itr = croniter(cron_expr, base)
        return itr.get_next(datetime)
