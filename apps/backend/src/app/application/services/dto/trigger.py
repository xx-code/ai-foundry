from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.entities.trigger import Trigger
from app.domain.enums.trigger import TriggerStatusType, TriggerTargetType, TriggerType


@dataclass
class CreateTriggerDto:
    user_id: UUID
    name: str
    trigger_type: TriggerType
    target_type: TriggerTargetType
    target_id: UUID
    timezone: str = "UTC"
    cron_expr: str | None = None
    due_at: datetime | None = None
    interval_sec: int | None = None
    payload: dict | None = None

    def to_model(self) -> Trigger:
        next_run_at = self.due_at if self.trigger_type == TriggerType.ONCE else None
        return Trigger(
            user_id=self.user_id,
            name=self.name,
            trigger_type=self.trigger_type,
            target_type=self.target_type,
            target_id=self.target_id,
            status=TriggerStatusType.ACTIVE,
            timezone=self.timezone,
            cron_expr=self.cron_expr,
            due_at=self.due_at,
            interval_sec=self.interval_sec,
            next_run_at=next_run_at,
            payload=self.payload,
        )


@dataclass
class UpdateTriggerDto:
    user_id: UUID
    trigger_id: UUID
    name: str | None = None
    status: TriggerStatusType | None = None
    cron_expr: str | None = None
    due_at: datetime | None = None
    interval_sec: int | None = None
    timezone: str | None = None
    payload: dict | None = None


@dataclass
class TriggerDto:
    id: str
    user_id: str
    name: str
    trigger_type: TriggerType
    target_type: TriggerTargetType
    target_id: str
    status: TriggerStatusType
    timezone: str
    cron_expr: str | None
    interval_sec: int | None
    due_at: datetime | None
    next_run_at: datetime | None
    payload: dict | None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_model(cls, data: Trigger) -> "TriggerDto":
        return cls(
            id=str(data.id),
            user_id=str(data.user_id),
            name=data.name,
            trigger_type=data.trigger_type,
            target_type=data.target_type,
            target_id=str(data.target_id),
            status=data.status,
            timezone=data.timezone,
            cron_expr=data.cron_expr,
            interval_sec=data.interval_sec,
            due_at=data.due_at,
            next_run_at=data.next_run_at,
            payload=data.payload,
            created_at=data.created_at,
            updated_at=data.updated_at,
        )
