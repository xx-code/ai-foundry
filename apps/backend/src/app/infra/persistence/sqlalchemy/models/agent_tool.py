from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.agent_tool import AgentTool
from app.domain.enums.ai_tool import AiToolType

from .base import Base


class AgentToolModel(Base):
    __tablename__ = "agent_tools"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    agent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
    )
    tool_id: Mapped[str] = mapped_column(String(100))
    tool_type: Mapped[AiToolType] = mapped_column(
        Enum(AiToolType, name="aitooltype", create_type=False)
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def to_domain(self) -> AgentTool:
        return AgentTool(
            id=self.id,
            agent_id=self.agent_id,
            tool_id=self.tool_id,
            tool_type=self.tool_type,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_domain(cls, entity: AgentTool) -> AgentToolModel:
        return cls(
            id=entity.id,
            agent_id=entity.agent_id,
            tool_id=entity.tool_id,
            tool_type=entity.tool_type,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
