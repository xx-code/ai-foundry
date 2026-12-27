from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.trigger_run import TriggerRun
from app.domain.enums.trigger import TriggerTargetType
from app.domain.enums.trigger_run import TriggerRunSource, TriggerRunStatus


@dataclass
class TriggerRunDto:
    id: str
    trigger_id: str
    idempotency_key: str
    target_type: TriggerTargetType
    target_id: str
    source: TriggerRunSource
    scheduled_for: datetime
    status: TriggerRunStatus
    attempt: int
    max_attempts: int
    input_payload: dict
    output_payload: dict | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_model(cls, data: TriggerRun) -> "TriggerRunDto":
        return cls(
            id=str(data.id),
            trigger_id=str(data.trigger_id),
            idempotency_key=data.idempotency_key,
            target_type=data.target_type,
            target_id=str(data.target_id),
            source=data.source,
            scheduled_for=data.scheduled_for,
            status=data.status,
            attempt=data.attempt,
            max_attempts=data.max_attempts,
            input_payload=data.input_payload,
            output_payload=data.output_payload,
            error=data.error,
            started_at=data.started_at,
            finished_at=data.finished_at,
            created_at=data.created_at,
            updated_at=data.updated_at,
        )
