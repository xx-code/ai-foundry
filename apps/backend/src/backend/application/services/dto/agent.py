from __future__ import annotations
from dataclasses import dataclass, field

from apps.backend.src.backend.domain.entities.agent import Agent
from apps.backend.src.backend.domain.entities.agent_tool import AgentTool
from apps.backend.src.backend.domain.entities.model import Model
from apps.backend.src.backend.domain.enums.ai_tool import AiToolType
from apps.backend.src.backend.domain.enums.mcp_client import McpClientApp


@dataclass
class AddAgentToolDto:
    agent_id: str
    user_id: str
    tool_id: str
    type: AiToolType

@dataclass
class UpdateAgentDto:
    user_id: str
    agent_id: str
    model_id: str | None
    name: str | None
    instruction: str | None

@dataclass
class CreateAgentDto:
    user_id: str
    name: str
    model_id: str
    instruction: str

@dataclass
class AgentToolDto:
    id: str
    tool_id: str
    name: str
    tool_type: AiToolType

    @classmethod
    def from_model(cls, tool: AgentTool,  mcp_app_names: dict[str, McpClientApp]) -> AgentToolDto:
        return AgentToolDto(
            id=str(tool.id),
            tool_id=tool._tool_id,
            name= tool._tool_id if tool.tool_type != AiToolType.MCP_SERVER else mcp_app_names.get(tool.tool_id, "N/A"), 
            tool_type=tool.tool_type 
        )

@dataclass
class AgentDto:
    id: str
    name: str
    model_id: str
    model_name: str
    instruction: str
    tools: list[AgentToolDto] = field(default_factory=list)

    @classmethod
    def from_model(
        cls,
        agent: Agent,
        model: Model,
        mcp_app_names: dict[str, McpClientApp] = {},
        agent_tools: list[AgentTool] | None = None,
    ) -> AgentDto:
        return AgentDto(
            id=str(agent.id),
            name=agent.name,
            model_id=str(model.id),
            model_name=model.name,
            instruction=agent.instruction if agent.instruction is not None else model.default_instruction,
            tools=[
                AgentToolDto.from_model(agent_tool, mcp_app_names)
                for agent_tool in (agent_tools or [])
            ]
        )
