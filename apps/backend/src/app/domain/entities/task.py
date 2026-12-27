from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity


class Task(Entity):
    def __init__(
            self,
            user_id: UUID,
            name: str,
            agent_id: UUID,
            output_schema: dict,
            input: dict | None = None,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._user_id = user_id
        self._name = name
        self._agent_id = agent_id
        self._input = input or {}
        self._output_schema = output_schema

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    def set_name(self, name: str) -> None:
        if self._name != name:
            self._name = name
            self._mark_changed()

    @property
    def agent_id(self) -> UUID:
        return self._agent_id

    def set_agent_id(self, agent_id: UUID) -> None:
        if self._agent_id != agent_id:
            self._agent_id = agent_id
            self._mark_changed()

    @property
    def input(self) -> dict:
        return self._input

    def set_input(self, input: dict | None) -> None:
        input = input or {}
        if self._input != input:
            self._input = input
            self._mark_changed()

    @property
    def output_schema(self) -> dict:
        return self._output_schema

    def set_output_schema(self, output_schema: dict) -> None:
        if self._output_schema != output_schema:
            self._output_schema = output_schema
            self._mark_changed()
