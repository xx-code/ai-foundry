from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity
from app.domain.enums.ai_tool import AiToolType


class AgentTool(Entity):
    def __init__(self,
                 agent_id: UUID,
                 tool_id: str,
                 tool_type: AiToolType,
                 id: UUID | None = None,
                 created_at: datetime | None = None,
                 updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._agent_id = agent_id
        self._tool_id = tool_id
        self._tool_type = tool_type

    @property
    def agent_id(self) -> UUID:
        return self._agent_id

    @property
    def tool_id(self) -> str:
        return self._tool_id

    @property
    def tool_type(self) -> AiToolType:
        return self._tool_type
