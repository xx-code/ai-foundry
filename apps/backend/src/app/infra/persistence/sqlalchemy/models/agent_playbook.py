from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.agent_playbook import AgenPlaybook

from .base import Base


class AgentPlaybookModel(Base):
    __tablename__ = "agent_playbooks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    agent_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
    )
    playbook_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("playbooks.id", ondelete="CASCADE"),
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    def to_domain(self) -> AgenPlaybook:
        return AgenPlaybook(
            id=self.id,
            agent_id=self.agent_id,
            playbook_id=self.playbook_id,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_domain(cls, entity: AgenPlaybook) -> AgentPlaybookModel:
        return cls(
            id=entity.id,
            agent_id=entity.agent_id,
            playbook_id=entity.playbook_id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
