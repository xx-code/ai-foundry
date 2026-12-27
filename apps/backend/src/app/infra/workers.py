from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.adapters.cron_translator import CroniterCronTranslator
from app.infra.persistence.sqlalchemy.models.trigger import TriggerModel
from app.infra.persistence.sqlalchemy.models.trigger_run import TriggerRunModel


cron_translator = CroniterCronTranslator()


CLAIM_DUE_TRIGGERS_SQL = text(
    """
    WITH due AS (
        SELECT id
        FROM triggers
        WHERE status = 'active'
          AND next_run_at <= NOW()
          AND (locked_until IS NULL OR locked_until < NOW())
        ORDER BY next_run_at ASC
        LIMIT :limit
        FOR UPDATE SKIP LOCKED
    )
    UPDATE triggers t
    SET locked_until = NOW() + INTERVAL '30 seconds',
        locked_by = :worker_id
    FROM due
    WHERE t.id = due.id
    RETURNING t.*;
    """
)


def _next_run_at(trigger: TriggerModel, base: datetime) -> datetime | None:
    try:
        tz = ZoneInfo(trigger.timezone or "UTC")
    except ZoneInfoNotFoundError:
        tz = timezone.utc
    base = base.astimezone(tz)

    if trigger.trigger_type == "once":
        return None
    if trigger.trigger_type == "interval" and trigger.interval_sec:
        return base + timedelta(seconds=trigger.interval_sec)
    if trigger.trigger_type == "cron" and trigger.cron_expr:
        return cron_translator.next_run(trigger.cron_expr, base)
    return None


def _source_for(trigger_type: str) -> str:
    mapping = {
        "once": "ONCE",
        "interval": "INTERVAL",
        "cron": "CRON",
        "webhook": "WEBHOOK",
    }
    return mapping.get(trigger_type, "MANUAL")


def claim_and_enqueue_due_triggers(session: Session, worker_id: str, limit: int = 50) -> int:
    """
    Atomically claim due triggers (FOR UPDATE SKIP LOCKED), create trigger_runs,
    and reschedule/complete the trigger in the same transaction.

    Returns the number of claimed triggers.
    """
    rows = session.execute(CLAIM_DUE_TRIGGERS_SQL, {"limit": limit, "worker_id": worker_id}).mappings().all()
    if not rows:
        return 0

    now = datetime.now(timezone.utc)
    claimed = 0

    for row in rows:
        trigger = session.get(TriggerModel, row["id"])
        if trigger is None:
            continue
        session.refresh(trigger)

        scheduled_for = trigger.next_run_at or now
        idempotency_key = f"{trigger.id}:{scheduled_for.isoformat()}"

        existing = session.execute(
            text("SELECT 1 FROM trigger_runs WHERE idempotency_key = :key LIMIT 1"),
            {"key": idempotency_key},
        ).first()
        if existing:
            # already enqueued; just release/rearm lock safely
            next_run = _next_run_at(trigger, scheduled_for)
            if trigger.trigger_type == "once":
                trigger.status = "completed"
                trigger.next_run_at = None
            else:
                trigger.next_run_at = next_run
            trigger.locked_until = None
            trigger.locked_by = None
            trigger.updated_at = now
            continue

        run = TriggerRunModel(
            id=uuid4(),
            trigger_id=trigger.id,
            idempotency_key=idempotency_key,
            target_type=trigger.target_type,
            target_id=trigger.target_id,
            source=_source_for(trigger.trigger_type),
            scheduled_for=scheduled_for,
            source_meta={"claimed_by": worker_id},
            output_payload=None,
            status="PENDING",
            attempt=0,
            max_attempts=3,
            next_attempt_at=None,
            started_at=None,
            finished_at=None,
            error=None,
            locked_until=None,
            locked_by=None,
            created_at=now,
            updated_at=now,
        )
        session.add(run)

        if trigger.trigger_type == "once":
            trigger.status = "completed"
            trigger.next_run_at = None
        else:
            trigger.next_run_at = _next_run_at(trigger, scheduled_for)

        # release claim lock after enqueue/rearm (lock was only a claim safety)
        trigger.locked_until = None
        trigger.locked_by = None
        trigger.updated_at = now
        claimed += 1

    session.flush()
    return claimed
