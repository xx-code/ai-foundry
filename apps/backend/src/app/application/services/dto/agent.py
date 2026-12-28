from __future__ import annotations
from dataclasses import dataclass, field
from uuid import UUID

from app.domain.entities.agent import Agent
from app.domain.entities.agent_tool import AgentTool
from app.domain.entities.model import Model
from app.domain.enums.ai_tool import AiToolType
from app.domain.enums.mcp_client import McpClientApp
from app.domain.value_objects.model_params import ModelParams
from langchain.messages import HumanMessage


@dataclass
class AddAgentToolDto:
    agent_id: str
    user_id: str
    tool_id: str
    type: AiToolType


@dataclass
class AddAgentPlaybookDto:
    agent_id: UUID
    user_id: UUID
    playbook_id: UUID


@dataclass
class UpdateAgentDto:
    user_id: str
    agent_id: str
    model_id: str | None
    name: str | None
    allowed_tools: list[str] | None
    instruction: str | None
    allowed_tools_provided: bool = False
    output_schema: dict | None = None
    output_schema_provided: bool = False
    instruction_provided: bool = False


@dataclass
class CreateAgentDto:
    user_id: str
    name: str
    model_id: str
    instruction: str | None
    output_schema: dict | None = None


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
            name=tool._tool_id if tool.tool_type != AiToolType.MCP_SERVER else mcp_app_names.get(
                tool.tool_id, "N/A"),
            tool_type=tool.tool_type
        )


@dataclass
class AgentDto:
    id: str
    name: str
    model_id: str
    model_name: str
    provider_key_id: UUID
    model_params: ModelParams
    instruction: str
    allowed_tools: list[str] | None = None
    output_schema: dict | None = None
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
            model_name=model.provider_model_id,
            model_params=model.params,
            provider_key_id=model.provider_key_id,
            instruction=agent.instruction if agent.instruction is not None else model.default_instruction,
            allowed_tools=(
                list(agent.allowed_tools)
                if agent.allowed_tools is not None
                else None
            ),
            output_schema=agent.output_schema,
            tools=[
                AgentToolDto.from_model(agent_tool, mcp_app_names)
                for agent_tool in (agent_tools or [])
            ]
        )


@dataclass
class AskAgentDto:
    agent_id: UUID
    message: HumanMessage
    session_id: str
