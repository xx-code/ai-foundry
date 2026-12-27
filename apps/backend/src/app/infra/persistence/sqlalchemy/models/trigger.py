from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.trigger import Trigger
from app.domain.enums.trigger import TriggerStatusType, TriggerTargetType, TriggerType

from .base import Base


class TriggerModel(Base):
    __tablename__ = "triggers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    name: Mapped[str] = mapped_column(String(255))
    trigger_type: Mapped[str] = mapped_column(String(50))
    target_type: Mapped[str] = mapped_column(String(50))
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(50))
    timezone: Mapped[str] = mapped_column(String(100), default="UTC")

    cron_expr: Mapped[str | None] = mapped_column(String(255), nullable=True)
    interval_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def to_domain(self) -> Trigger:
        return Trigger(
            id=self.id,
            user_id=self.user_id,
            name=self.name,
            trigger_type=TriggerType(self.trigger_type),
            target_type=TriggerTargetType(self.target_type),
            target_id=self.target_id,
            status=TriggerStatusType(self.status),
            timezone=self.timezone,
            cron_expr=self.cron_expr,
            interval_sec=self.interval_sec,
            due_at=self.due_at,
            payload=self.payload,
            next_run_at=self.next_run_at,
            locked_until=self.locked_until,
            locked_by=self.locked_by,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_domain(cls, entity: Trigger) -> "TriggerModel":
        return cls(
            id=entity.id,
            user_id=entity.user_id,
            name=entity.name,
            trigger_type=entity.trigger_type.value,
            target_type=entity.target_type.value,
            target_id=entity.target_id,
            status=entity.status.value,
            timezone=entity.timezone,
            cron_expr=entity.cron_expr,
            interval_sec=entity.interval_sec,
            due_at=entity.due_at,
            payload=entity.payload,
            next_run_at=entity.next_run_at,
            locked_until=entity.locked_until,
            locked_by=entity.locked_by,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
