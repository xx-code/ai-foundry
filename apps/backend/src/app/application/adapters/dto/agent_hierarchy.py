from dataclasses import dataclass
from uuid import UUID

from app.domain.entities.agent import Agent


@dataclass
class AgentHierarchyDto:
    parent_agent_id: UUID
    agent: Agent
