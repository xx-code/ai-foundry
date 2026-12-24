from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.application.services.dto.playbook import (
    AgentPlaybookDto,
    CreatePlaybookDto,
    PlaybookDto,
    UpdatePlaybookDto,
)


class PlaybookResponse(BaseModel):
    id: str
    user_id: str
    name: str
    description: str
    instruction_md: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_service(cls, dto: PlaybookDto) -> PlaybookResponse:
        return cls(
            id=dto.id,
            user_id=dto.user_id,
            name=dto.name,
            description=dto.description,
            instruction_md=dto.instruction_md,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class AgentPlaybookResponse(BaseModel):
    id: str
    agent_id: str
    playbook: PlaybookResponse

    @classmethod
    def from_service(cls, dto: AgentPlaybookDto) -> AgentPlaybookResponse:
        return cls(
            id=dto.id,
            agent_id=dto.agent_id,
            playbook=PlaybookResponse.from_service(dto.playbook),
        )


class CreatePlaybookRequest(BaseModel):
    name: str
    description: str
    instruction_md: str

    def to_domain(self, user_id: UUID) -> CreatePlaybookDto:
        return CreatePlaybookDto(
            user_id=user_id,
            name=self.name,
            description=self.description,
            instruction_md=self.instruction_md,
        )


class UpdatePlaybookRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    instruction_md: str | None = None

    def to_domain(self, playbook_id: UUID, user_id: UUID) -> UpdatePlaybookDto:
        return UpdatePlaybookDto(
            user_id=user_id,
            playbook_id=playbook_id,
            name=self.name,
            description=self.description,
            instruction_md=self.instruction_md,
        )
