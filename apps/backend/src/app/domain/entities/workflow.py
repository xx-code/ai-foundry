from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity


class Workflow(Entity):
    def __init__(
            self,
            user_id: UUID,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._user_id = user_id

    @property
    def user_id(self) -> UUID:
        return self._user_id
