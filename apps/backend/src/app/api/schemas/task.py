from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.application.services.dto.task import CreateTaskDto, TaskDto, UpdateTaskDto


class TaskResponse(BaseModel):
    id: str
    user_id: str
    name: str
    agent_id: str
    input: dict
    output_schema: dict
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_service(cls, dto: TaskDto) -> "TaskResponse":
        return cls(
            id=dto.id,
            user_id=dto.user_id,
            name=dto.name,
            agent_id=dto.agent_id,
            input=dto.input,
            output_schema=dto.output_schema,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class CreateTaskRequest(BaseModel):
    name: str
    agent_id: UUID
    input: dict | None = None
    output_schema: dict

    def to_domain(self, user_id: UUID) -> CreateTaskDto:
        return CreateTaskDto(
            user_id=user_id,
            name=self.name,
            agent_id=self.agent_id,
            input=self.input,
            output_schema=self.output_schema,
        )


class UpdateTaskRequest(BaseModel):
    name: str | None = None
    agent_id: UUID | None = None
    input: dict | None = None
    output_schema: dict | None = None

    def to_domain(self, task_id: UUID, user_id: UUID) -> UpdateTaskDto:
        return UpdateTaskDto(
            user_id=user_id,
            task_id=task_id,
            name=self.name,
            agent_id=self.agent_id,
            input=self.input,
            output_schema=self.output_schema,
        )
