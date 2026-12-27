from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.entities.task import Task


def unwrap_output_schema(output_schema: dict) -> dict:
    """Accept either a raw JSON Schema object or a LangChain-style wrapped schema."""
    if (
        "name" in output_schema
        and isinstance(output_schema.get("schema"), dict)
        and "type" not in output_schema
    ):
        return output_schema["schema"]
    return output_schema


@dataclass
class CreateTaskDto:
    user_id: UUID
    name: str
    agent_id: UUID
    output_schema: dict
    input: dict | None = None


@dataclass
class UpdateTaskDto:
    user_id: UUID
    task_id: UUID
    name: str | None = None
    agent_id: UUID | None = None
    input: dict | None = None
    output_schema: dict | None = None


@dataclass
class TaskDto:
    id: str
    user_id: str
    name: str
    agent_id: str
    input: dict
    output_schema: dict
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def from_model(cls, model: Task) -> "TaskDto":
        return cls(
            id=str(model.id),
            user_id=str(model.user_id),
            name=model.name,
            agent_id=str(model.agent_id),
            input=model.input,
            output_schema=model.output_schema,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
