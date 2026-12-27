from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.task import Task

from .base import Base


class TaskModel(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    name: Mapped[str] = mapped_column(String(255))
    agent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agents.id", ondelete="RESTRICT"),
    )
    input: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_schema: Mapped[dict] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def to_domain(self) -> Task:
        return Task(
            id=self.id,
            user_id=self.user_id,
            name=self.name,
            agent_id=self.agent_id,
            input=self.input,
            output_schema=self.output_schema,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_domain(cls, entity: Task) -> TaskModel:
        return cls(
            id=entity.id,
            user_id=entity.user_id,
            name=entity.name,
            agent_id=entity.agent_id,
            input=entity.input,
            output_schema=entity.output_schema,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
