from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.application.services.dto.trigger import CreateTriggerDto, TriggerDto, UpdateTriggerDto
from app.application.services.dto.trigger_run import TriggerRunDto
from app.domain.enums.trigger import TriggerStatusType, TriggerTargetType, TriggerType
from app.domain.enums.trigger_run import TriggerRunSource, TriggerRunStatus


class TriggerResponse(BaseModel):
    id: str
    user_id: str
    name: str
    trigger_type: TriggerType
    target_type: TriggerTargetType
    target_id: str
    status: TriggerStatusType
    timezone: str
    cron_expr: str | None = None
    interval_sec: int | None = None
    due_at: datetime | None = None
    next_run_at: datetime | None = None
    payload: dict | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_service(cls, dto: TriggerDto) -> "TriggerResponse":
        return cls(
            id=dto.id,
            user_id=dto.user_id,
            name=dto.name,
            trigger_type=dto.trigger_type,
            target_type=dto.target_type,
            target_id=dto.target_id,
            status=dto.status,
            timezone=dto.timezone,
            cron_expr=dto.cron_expr,
            interval_sec=dto.interval_sec,
            due_at=dto.due_at,
            next_run_at=dto.next_run_at,
            payload=dto.payload,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class CreateTriggerRequest(BaseModel):
    name: str
    trigger_type: TriggerType
    target_type: TriggerTargetType
    target_id: UUID
    timezone: str = "UTC"
    cron_expr: str | None = None
    due_at: datetime | None = None
    interval_sec: int | None = Field(default=None, gt=0)
    payload: dict | None = None

    def to_domain(self, user_id: UUID) -> CreateTriggerDto:
        return CreateTriggerDto(
            user_id=user_id,
            name=self.name,
            trigger_type=self.trigger_type,
            target_type=self.target_type,
            target_id=self.target_id,
            timezone=self.timezone,
            cron_expr=self.cron_expr,
            due_at=self.due_at,
            interval_sec=self.interval_sec,
            payload=self.payload,
        )


class UpdateTriggerRequest(BaseModel):
    name: str | None = None
    status: TriggerStatusType | None = None
    cron_expr: str | None = None
    due_at: datetime | None = None
    interval_sec: int | None = Field(default=None, gt=0)
    timezone: str | None = None
    payload: dict | None = None

    def to_domain(self, trigger_id: UUID, user_id: UUID) -> UpdateTriggerDto:
        return UpdateTriggerDto(
            user_id=user_id,
            trigger_id=trigger_id,
            name=self.name,
            status=self.status,
            cron_expr=self.cron_expr,
            due_at=self.due_at,
            interval_sec=self.interval_sec,
            timezone=self.timezone,
            payload=self.payload,
        )


class TriggerRunResponse(BaseModel):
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
    input_payload: dict[str, Any]
    output_payload: dict[str, Any] | None = None
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_service(cls, dto: TriggerRunDto) -> "TriggerRunResponse":
        return cls(
            id=dto.id,
            trigger_id=dto.trigger_id,
            idempotency_key=dto.idempotency_key,
            target_type=dto.target_type,
            target_id=dto.target_id,
            source=dto.source,
            scheduled_for=dto.scheduled_for,
            status=dto.status,
            attempt=dto.attempt,
            max_attempts=dto.max_attempts,
            input_payload=dto.input_payload,
            output_payload=dto.output_payload,
            error=dto.error,
            started_at=dto.started_at,
            finished_at=dto.finished_at,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )
