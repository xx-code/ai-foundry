from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from typing import Any, ClassVar, TypeAlias
from uuid import UUID, uuid4

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.tools import BaseTool, ToolException
from langchain_core.tools.base import ArgsSchema
from pydantic import BaseModel, Field, PrivateAttr

from app.application.services.agents.agent_middleware import (
    clear_run_context,
    set_run_context,
)
from app.application.services.dto.agent import AskAgentDto
from app.domain.entities.agent import Agent
from app.domain.repositories.repository import Repository

PreparedAgent: TypeAlias = tuple[Any, Sequence[BaseMessage], dict[str, Any], dict[str, str]]
PrepareAgent: TypeAlias = Callable[[AskAgentDto, Any | None], PreparedAgent]


class SubAgentInput(BaseModel):
    sub_agent_id: UUID = Field(description="UUID of one of the listed sub-agents")
    task: str = Field(min_length=1, description="Specific task to delegate")


class SubAgentTool(BaseTool):
    allowlist_exempt: ClassVar[bool] = True
    name: str = "delegate_to_subagent"
    description: str = (
        "Delegate a specific task to one of this agent's configured sub-agents."
    )
    args_schema: ArgsSchema | None = SubAgentInput

    _agent_repo: Repository[Agent] = PrivateAttr()
    _user_id: UUID = PrivateAttr()
    _allowed_sub_agent_ids: set[UUID] = PrivateAttr(default_factory=set)
    _session_id: str = PrivateAttr()
    _parent_run_context: dict[str, str] = PrivateAttr(default_factory=dict)
    _call_prepare_agent: PrepareAgent = PrivateAttr()

    def __init__(
        self,
        *,
        agent_repo: Repository[Agent],
        user_id: UUID,
        sub_agents: list[Agent],
        session_id: str,
        parent_run_context: dict[str, str],
        call_prepare_agent: PrepareAgent,
    ) -> None:
        available_agents = ", ".join(
            f"{agent.name} (id: {agent.id})" for agent in sub_agents
        )
        super().__init__(
            handle_tool_error=True,
            description=(
                f"Delegate work to one configured sub-agent. Available agents: "
                f"{available_agents}. Use the matching UUID and provide a clear task."
            )
        )
        self._agent_repo = agent_repo
        self._user_id = user_id
        self._allowed_sub_agent_ids = {agent.id for agent in sub_agents}
        self._session_id = session_id
        self._parent_run_context = dict(parent_run_context)
        self._call_prepare_agent = call_prepare_agent

    @staticmethod
    def _extract_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and block.get("type") == "text"
            )
        return str(content)

    def _run(self, sub_agent_id: UUID, task: str) -> str:
        if sub_agent_id not in self._allowed_sub_agent_ids:
            raise ToolException("The selected agent is not configured as a sub-agent")

        sub_agent = self._agent_repo.get(sub_agent_id)
        if sub_agent is None or sub_agent.user_id != self._user_id:
            raise ToolException("The selected sub-agent is unavailable")

        ask = AskAgentDto(
            agent_id=sub_agent_id,
            message=HumanMessage(task),
            session_id=f"{self._session_id}:subagent:{sub_agent_id}:{uuid4()}",
        )

        try:
            child_agent, _, payload, run_context = self._call_prepare_agent(ask, None)
            result = child_agent.invoke(payload, context=run_context)
            structured = result.get("structured_response")
            if isinstance(structured, BaseModel):
                structured = structured.model_dump()
            if isinstance(structured, (dict, list)):
                response = json.dumps(structured, ensure_ascii=False)
                if response.strip():
                    return response
            messages = result.get("messages", [])
            last_ai = next(
                (message for message in reversed(messages) if isinstance(message, AIMessage)),
                None,
            )
            if last_ai is None:
                raise ToolException("The sub-agent returned no assistant response")
            response = self._extract_text(last_ai.content)
            if not response.strip():
                raise ToolException("The sub-agent returned an empty response")
            return response
        finally:
            clear_run_context()
            if self._parent_run_context:
                set_run_context(**self._parent_run_context)
