from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.application.services.dto.agent import (
    AddAgentToolDto,
    AgentDto,
    AgentToolDto,
    AskAgentDto,
    CreateAgentDto,
    UpdateAgentDto,
)
from app.application.adapters.dto.agent_hierarchy import AgentHierarchyDto
from app.application.services.dto.chat import ChatModelDto
from app.domain.enums.ai_tool import AiToolType
from langchain.messages import HumanMessage


class AgentToolResponse(BaseModel):
    id: str
    tool_id: str
    name: str
    tool_type: AiToolType

    @classmethod
    def from_service(cls, dto: AgentToolDto) -> AgentToolResponse:
        return cls(
            id=dto.id,
            tool_id=dto.tool_id,
            name=dto.name,
            tool_type=dto.tool_type,
        )


class AgentResponse(BaseModel):
    id: str
    name: str
    model_id: str
    model_name: str
    instruction: str
    allowed_tools: list[str] | None = None
    output_schema: dict[str, Any] | None = None
    tools: list[AgentToolResponse]

    @classmethod
    def from_service(cls, dto: AgentDto) -> AgentResponse:
        return cls(
            id=dto.id,
            name=dto.name,
            model_id=dto.model_id,
            model_name=dto.model_name,
            instruction=dto.instruction,
            allowed_tools=dto.allowed_tools,
            output_schema=dto.output_schema,
            tools=[AgentToolResponse.from_service(tool) for tool in dto.tools],
        )


class AgentTeamMemberResponse(BaseModel):
    parent_agent_id: str
    agent_id: str
    name: str

    @classmethod
    def from_service(cls, dto: AgentHierarchyDto) -> AgentTeamMemberResponse:
        return cls(
            parent_agent_id=str(dto.parent_agent_id),
            agent_id=str(dto.agent.id),
            name=dto.agent.name,
        )


class CreateAgentRequest(BaseModel):
    name: str
    model_id: str
    instruction: str | None = None
    output_schema: dict[str, Any] | None = None

    def to_domain(self, user_id: str) -> CreateAgentDto:
        return CreateAgentDto(
            user_id=user_id,
            name=self.name,
            model_id=self.model_id,
            instruction=self.instruction,
            output_schema=self.output_schema,
        )


class UpdateAgentRequest(BaseModel):
    name: str | None = None
    model_id: str | None = None
    allowed_tools: list[str] | None = None
    instruction: str | None = None
    output_schema: dict[str, Any] | None = None

    def to_domain(self, agent_id: str, user_id: str) -> UpdateAgentDto:
        return UpdateAgentDto(
            user_id=user_id,
            agent_id=agent_id,
            model_id=self.model_id,
            name=self.name,
            allowed_tools=self.allowed_tools,
            instruction=self.instruction,
            allowed_tools_provided="allowed_tools" in self.model_fields_set,
            output_schema=self.output_schema,
            output_schema_provided="output_schema" in self.model_fields_set,
            instruction_provided="instruction" in self.model_fields_set,
        )


class AddAgentToolRequest(BaseModel):
    tool_id: str
    type: AiToolType

    def to_domain(self, agent_id: str, user_id: str) -> AddAgentToolDto:
        return AddAgentToolDto(
            agent_id=agent_id,
            user_id=user_id,
            tool_id=self.tool_id,
            type=self.type,
        )


class AskAgentRequest(BaseModel):
    message: str
    session_id: str

    def to_domain(self, agent_id: str) -> AskAgentDto:
        return AskAgentDto(
            agent_id=UUID(agent_id),
            message=HumanMessage(self.message),
            session_id=self.session_id,
        )


class AgentRunResponse(BaseModel):
    response: Any
    usage_metadata: Any = None
    session_id: str
    tool_usage: Any = None

    @classmethod
    def from_service(cls, dto: ChatModelDto) -> AgentRunResponse:
        return cls(
            response=dto.response,
            usage_metadata=dto.usage_info,
            session_id=dto.session_id,
            tool_usage=dto.tool_usage
        )
