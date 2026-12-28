from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity
from app.domain.exception import ValidationException, NotFoundException


class Agent(Entity):

    def __init__(
            self,
            user_id: UUID,
            name: str,
            model_id: UUID,
            instruction: str | None = None,
            sub_agent_ids: list[UUID] | None = None,
            allowed_tools: list[str] | None = None,  # allow tools is None so agent can use all tools
            output_schema: dict | None = None,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._user_id = user_id
        self._name = name
        self._model_id = model_id
        self._instruction = instruction
        self._sub_agent_ids = list(sub_agent_ids or [])
        self._output_schema = output_schema
        self._allowed_tools = allowed_tools

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    def set_name(self, name: str):
        if self._name != name:
            self._name = name
            self._mark_changed()

    @property
    def model_id(self) -> UUID:
        return self._model_id

    def set_model_id(self, model_id: UUID):
        if self._model_id != model_id:
            self._model_id = model_id
            self._mark_changed()

    @property
    def instruction(self) -> str | None:
        return self._instruction

    def set_instruction(self, instruction: str | None):
        if self._instruction != instruction:
            self._instruction = instruction
            self._mark_changed()

    @property
    def sub_agent_ids(self) -> list[UUID]:
        return self._sub_agent_ids

    def add_sub_agent_id(self, sub_agent_id: UUID):
        if sub_agent_id == self.id:
            raise ValidationException("SUB_AGENT_CYCLE", "un agent ne peut pas etre son propre sous-agent")
        if sub_agent_id in self._sub_agent_ids:
            raise ValidationException("SUB_AGENT_ALREADY_EXIST", "cette agent exist deja")
        self._sub_agent_ids.append(sub_agent_id)
        self._mark_changed()

    def remove_sub_agent_id(self, sub_agent_id: UUID):
        if sub_agent_id not in self._sub_agent_ids:
            raise NotFoundException("SUB_AGENT_ID_NOT_FOUND", "cette agent n'exist pas")
        self._sub_agent_ids.remove(sub_agent_id)
        self._mark_changed()

    @property
    def allowed_tools(self) -> list[str] | None:
        return self._allowed_tools

    def set_allowed_tools(self, allowed_tools: list[str] | None):
        if self._allowed_tools != allowed_tools:
            self._allowed_tools = allowed_tools
            self._mark_changed()

    @property
    def output_schema(self) -> dict | None:
        return self._output_schema

    def set_output_schema(self, output_schema: dict | None):
        if self._output_schema != output_schema:
            self._output_schema = output_schema
            self._mark_changed()
