from typing import Protocol
from uuid import UUID

from app.application.adapters.dto.agent_hierarchy import AgentHierarchyDto


class AgentHierarchyAdapter(Protocol):
    """Return a list hierarchy (tree) of agent an his team"""
    def list(self, agent_id: UUID) -> list[AgentHierarchyDto]:
        ...
