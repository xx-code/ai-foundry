from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity


class Playbook(Entity):
    def __init__(
            self,
            user_id: UUID,
            name: str,
            description: str,
            instruction_md: str,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._user_id = user_id
        self._name = name
        self._description = description
        self._instruction_md = instruction_md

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
    def description(self) -> str:
        return self._description

    def set_description(self, desc: str):
        if self._description != desc:
            self._description = desc
            self._mark_changed()

    @property
    def instruction_md(self) -> str:
        return self._instruction_md

    def set_instruction_md(self, instruction_md: str):
        if self._instruction_md != instruction_md:
            self._instruction_md = instruction_md
            self._mark_changed()
