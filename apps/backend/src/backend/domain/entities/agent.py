from datetime import datetime
from uuid import UUID

from apps.backend.src.backend.domain.entities.entity import Entity


class Agent(Entity):

    def __init__(self, 
                 user_id: UUID,
                 name: str,
                 model_id: UUID,
                 instruction: str | None = None, 
                 id: UUID | None = None, 
                 created_at: datetime | None = None, 
                 updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._user_id = user_id
        self._name = name
        self._model_id = model_id
        self._instruction = instruction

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
        if self._instruction != self.instruction:
            self._instruction = instruction
    