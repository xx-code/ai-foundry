from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.entities.playbook import Playbook


@dataclass
class CreatePlaybookDto:
    user_id: UUID
    name: str
    description: str
    instruction_md: str


@dataclass
class UpdatePlaybookDto:
    user_id: UUID
    playbook_id: UUID
    name: str | None = None
    description: str | None = None
    instruction_md: str | None = None


@dataclass
class PlaybookDto:
    id: str
    user_id: str
    name: str
    description: str
    instruction_md: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_model(cls, model: Playbook) -> PlaybookDto:
        return cls(
            id=str(model.id),
            user_id=str(model.user_id),
            name=model.name,
            description=model.description,
            instruction_md=model.instruction_md,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


@dataclass
class AgentPlaybookDto:
    id: str
    agent_id: str
    playbook: PlaybookDto
