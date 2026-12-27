from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.trigger_run import TriggerRun
from app.domain.enums.trigger import TriggerTargetType
from app.domain.enums.trigger_run import TriggerRunSource, TriggerRunStatus

from .base import Base


class TriggerRunModel(Base):
    __tablename__ = "trigger_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    trigger_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("triggers.id", ondelete="CASCADE"),
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), unique=True)
    target_type: Mapped[str] = mapped_column(String(50))
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    source: Mapped[str] = mapped_column(String(50))
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    input_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    status: Mapped[str] = mapped_column(String(50))
    attempt: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def to_domain(self) -> TriggerRun:
        return TriggerRun(
            id=self.id,
            trigger_id=self.trigger_id,
            idempotency_key=self.idempotency_key,
            target_type=TriggerTargetType(self.target_type),
            target_id=self.target_id,
            source=TriggerRunSource(self.source),
            scheduled_for=self.scheduled_for,
            input_payload=self.input_payload,
            output_payload=self.output_payload,
            status=TriggerRunStatus(self.status),
            attempt=self.attempt,
            max_attempts=self.max_attempts,
            next_attempt_at=self.next_attempt_at,
            started_at=self.started_at,
            finished_at=self.finished_at,
            error=self.error,
            locked_until=self.locked_until,
            locked_by=self.locked_by,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_domain(cls, entity: TriggerRun) -> "TriggerRunModel":
        return cls(
            id=entity.id,
            trigger_id=entity.trigger_id,
            idempotency_key=entity.idempotency_key,
            target_type=entity.target_type.value,
            target_id=entity.target_id,
            source=entity.source.value,
            scheduled_for=entity.scheduled_for,
            input_payload=entity.input_payload,
            output_payload=entity.output_payload,
            status=entity.status.value,
            attempt=entity.attempt,
            max_attempts=entity.max_attempts,
            next_attempt_at=entity.next_attempt_at,
            started_at=entity.started_at,
            finished_at=entity.finished_at,
            error=entity.error,
            locked_until=entity.locked_until,
            locked_by=entity.locked_by,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
