from collections.abc import Iterator
from uuid import UUID

from app.application.adapters.mcp_client_tool import McpClientTool
from app.application.services.dto.agent import AddAgentToolDto, AgentDto, CreateAgentDto, UpdateAgentDto
from app.application.services.dto.base import CreatedDto, ListDto, Result
from app.application.services.dto.chat import ChatModelDto
from app.application.services.user_mcp_tool import UserMcpToolServerService
from app.domain.entities.agent import Agent
from app.domain.entities.agent_tool import AgentTool
from app.domain.entities.model import Model
from app.domain.entities.user import User
from app.domain.enums.ai_tool import AiToolType
from app.domain.exception import ForbiddenException, NotFoundException
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork


class AgentService:
    def __init__(
            self,
            user_repo: Repository[User],
            agent_repo: Repository[Agent],
            agent_tool_repo: Repository[AgentTool],
            model_repo: Repository[Model],
            user_mcp_service: UserMcpToolServerService,
            mcp_client_tools: McpClientTool,
            uow: UnitOfWork) -> None:
        self._user_repo = user_repo
        self._agent_repo = agent_repo
        self._model_repo = model_repo
        self._user_mcp_service = user_mcp_service
        self._agent_tool_repo = agent_tool_repo
        self._mcp_client_tools = mcp_client_tools
        self._uow = uow

    def get_agent(self, agent_id: str) -> Result[AgentDto]:
        try:
            agent = self._agent_repo.get(UUID(agent_id))

            if agent is None:
                raise NotFoundException(
                    "AGENT_NOT_FOUND", "agent est introuvable")

            model = self._model_repo.get(agent.model_id)
            if model is None:
                raise NotFoundException(
                    "AGENT_MODEL_NOT_FOUND", "modele de l'agent est introuvable")

            query = Query(
                conditions=(
                    Condition(field="agent_id",
                              operator=Comparator.EQUAL, value=agent.id),
                )
            )

            agent_tools = list(self._agent_tool_repo.get_all(query).items)
            mcp_tools = self._user_mcp_service.get_mcp_servers(
                str(agent.user_id)).get_or_throw()
            mcp_tool_names = {tool.id: tool.app for tool in mcp_tools.items}

            return Result.success(AgentDto.from_model(agent, model, mcp_tool_names, agent_tools))
        except Exception as e:
            return Result.fail(e)

    def get_agents(self, user_id: UUID) -> Result[ListDto[AgentDto]]:
        try:
            user = self._user_repo.get(user_id)

            if user is None:
                raise NotFoundException(
                    "USER_NOT_FOUND", "l'utilisateur est introuvable")

            query = Query(
                conditions=(
                    Condition(field="user_id",
                              operator=Comparator.EQUAL, value=user_id),
                )
            )
            agents = self._agent_repo.get_all(query=query)
            models = self._model_repo.get_many_by_ids(
                ids=[str(agent.model_id) for agent in agents.items])
            models_by_id = {str(model.id): model for model in models}

            agent_dtos = []
            for agent in agents.items:
                model = models_by_id.get(str(agent.model_id))
                if model is None:
                    raise NotFoundException(
                        "AGENT_MODEL_NOT_FOUND", "modele de l'agent est introuvable")
                agent_dtos.append(AgentDto.from_model(agent, model))

            return Result.success(
                ListDto(
                    items=agent_dtos,
                    total=agents.total
                )
            )
        except Exception as e:
            return Result.fail(e)

    def create_agent(self, input: CreateAgentDto) -> Result[CreatedDto]:
        try:
            user_id = UUID(input.user_id)
            user = self._user_repo.get(user_id)
            if user is None:
                raise NotFoundException(
                    "USER_NOT_FOUND", "l'utilisateur est introuvable")

            model = self._model_repo.get(UUID(input.model_id))
            if model is None:
                raise NotFoundException(
                    "MODEL_NOT_FOUND", "le model est introuvable")

            new_agent = Agent(user_id, input.name, model.id, input.instruction)

            self._agent_repo.create(new_agent)
            self._uow.commit()

            return Result.success(CreatedDto(str(new_agent.id)))
        except Exception as e:
            return Result.fail(e)

    def update_agent(self, input: UpdateAgentDto) -> Result[None]:
        try:
            user_id = UUID(input.user_id)
            user = self._user_repo.get(user_id)

            if user is None:
                raise NotFoundException(
                    "USER_NOT_FOUND", "l'utilisateur est introuvable")

            agent = self._agent_repo.get(UUID(input.agent_id))
            if agent is None:
                raise NotFoundException(
                    "AGENT_NOT_FOUND", "l'agent est introuvable")

            if input.name is not None:
                agent.set_name(input.name)

            agent.set_instruction(input.instruction)

            if input.model_id is not None:
                model = self._model_repo.get(UUID(input.model_id))
                if model is None:
                    raise NotFoundException(
                        "MODEL_NOT_FOUND", "model est introuvable")
                agent.set_model_id(UUID(input.model_id))

            if agent.has_changed:
                self._agent_repo.update(agent)
                self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def delete_agent(self, id: str, user_id: str) -> Result[None]:
        try:
            agent = self._agent_repo.get(UUID(id))
            if agent is None:
                raise NotFoundException(
                    "AGENT_NOT_FOUND", "l'agent est introuvable")

            if agent.user_id != user_id:
                raise ForbiddenException("AGENT_USER_FORBIDDEN")

            self._agent_repo.delete(str(agent.id))

            self._uow.commit()
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def add_tool(
                self,
                input: AddAgentToolDto,
            ) -> Result[None]:
        try:
            agent_id = UUID(input.agent_id)
            agent = self._agent_repo.get(agent_id)
            if agent is None:
                raise NotFoundException(
                    "AGENT_NOT_FOUND", "agent est introuvable")

            if UUID(input.user_id) != agent.user_id:
                raise ForbiddenException("MODEL_USER_FORBIDDEN")

            tool = AgentTool(
                agent_id=agent_id,
                tool_id="",
                tool_type=AiToolType.WEB_SEARCH
            )
            if input.type == AiToolType.CODE_INTERPRETOR or input.type == AiToolType.WEB_SEARCH:
                tool = AgentTool(
                    agent_id=tool.agent_id,
                    tool_id=input.type.value,
                    tool_type=input.type
                )
            else:
                mcp_server = self._user_mcp_service.get_user_mcp_server(
                    input.tool_id).get_or_throw()
                tool = AgentTool(
                    agent_id=tool.agent_id,
                    tool_id=str(mcp_server.id),
                    tool_type=AiToolType.MCP_SERVER
                )

            self._agent_tool_repo.create(tool)
            self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def remove_tool(
                self,
                agent_id: str,
                id: str,
                user_id: str
            ) -> Result[None]:
        try:
            agent = self._agent_repo.get(UUID(agent_id))
            if agent is None:
                raise NotFoundException(
                    "AGENT_NOT_FOUND", "agent est introuvable")

            if agent.user_id == UUID(user_id):
                raise ForbiddenException("AGENT_USER_FORBIDDEN")

            tool = self._agent_tool_repo.get(UUID(id))
            if tool is None:
                raise NotFoundException(
                    "AGENT_TOOL_NOT_FOUND", "le tool du model est introuvable")

            if tool.agent_id == UUID(agent_id):
                raise ForbiddenException(
                    "DELETE_TOOL_AGENT_FORBIDDEN", "the tool is not bellow the agent")

            self._agent_tool_repo.delete(id)
            self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def run_agent(self) -> Result[ChatModelDto]:
        ...

    def run_agent_stream(self) -> Iterator[ChatModelDto]:
        ...
