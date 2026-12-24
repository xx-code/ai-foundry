from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity


class AgenPlaybook(Entity):
    def __init__(
            self,
            agent_id: UUID,
            playbook_id: UUID,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._agent_id = agent_id
        self._playbook_id = playbook_id

    @property
    def agent_id(self) -> UUID:
        return self._agent_id

    @property
    def playbook_id(self) -> UUID:
        return self._playbook_id
