from collections import deque
import logging
from uuid import UUID

from app.application.adapters.agent_hierarchy import AgentHierarchyAdapter
from app.application.adapters.dto.agent_hierarchy import AgentHierarchyDto
from app.domain.entities.agent import Agent
from app.domain.repositories.repository import Repository

logger = logging.getLogger(__name__)


class RepositoryAgentHierarchyAdapter(AgentHierarchyAdapter):
    def __init__(self, agent_repo: Repository[Agent]) -> None:
        self._agent_repo = agent_repo

    def list(self, agent_id: UUID) -> list[AgentHierarchyDto]:
        root = self._agent_repo.get(agent_id)
        if root is None:
            return []

        result: list[AgentHierarchyDto] = []
        visited = {root.id}
        pending = deque(
            (root.id, sub_agent_id)
            for sub_agent_id in root.sub_agent_ids
        )

        while pending:
            parent_id, sub_agent_id = pending.popleft()
            if sub_agent_id in visited:
                continue

            sub_agent = self._agent_repo.get(sub_agent_id)
            if sub_agent is None:
                logger.warning(
                    "Agent %s references missing sub-agent %s",
                    parent_id,
                    sub_agent_id,
                )
                continue
            if sub_agent.user_id != root.user_id:
                logger.warning(
                    "Ignoring cross-user sub-agent relationship %s -> %s",
                    parent_id,
                    sub_agent_id,
                )
                continue

            visited.add(sub_agent.id)
            result.append(AgentHierarchyDto(parent_agent_id=parent_id, agent=sub_agent))
            pending.extend(
                (sub_agent.id, child_id)
                for child_id in sub_agent.sub_agent_ids
            )

        return result
