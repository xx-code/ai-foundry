from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.agent import Agent

from .base import Base


class AgentModel(Base):
    __tablename__ = "agents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("models.id", ondelete="CASCADE"),
    )
    name: Mapped[str] = mapped_column(String(100))
    instruction: Mapped[str | None] = mapped_column(Text, nullable=True)
    sub_agent_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    allowed_tools: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    output_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def to_domain(self) -> Agent:
        return Agent(
            id=self.id,
            user_id=self.user_id,
            model_id=self.model_id,
            name=self.name,
            instruction=self.instruction,
            sub_agent_ids=[uuid.UUID(agent_id) for agent_id in self.sub_agent_ids],
            allowed_tools=list(self.allowed_tools) if self.allowed_tools is not None else None,
            output_schema=self.output_schema,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_domain(cls, entity: Agent) -> AgentModel:
        return cls(
            id=entity.id,
            user_id=entity.user_id,
            model_id=entity.model_id,
            name=entity.name,
            instruction=entity.instruction,
            sub_agent_ids=[str(agent_id) for agent_id in entity.sub_agent_ids],
            allowed_tools=list(entity.allowed_tools) if entity.allowed_tools is not None else None,
            output_schema=entity.output_schema,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
