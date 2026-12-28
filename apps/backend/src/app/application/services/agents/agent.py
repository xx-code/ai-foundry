import json
import logging
from collections.abc import Iterator
from typing import Any
from uuid import UUID, uuid4

from app.application.adapters.agent_hierarchy import AgentHierarchyAdapter
from app.application.adapters.chat_temporal_session import ChatTemporalSession
from app.application.adapters.dto.agent_hierarchy import AgentHierarchyDto
from app.application.adapters.dto.tool import Tool
from app.application.services.ai_provider_key import AiProviderKeyService
from app.application.services.ai_tool import AiToolService
from app.application.services.dto.ai_tool import ToolSelectionDto
from app.application.services.agents.agent_tool import SubAgentTool
from app.domain.entities.playbook import Playbook
from app.domain.entities.task import Task
from app.domain.enums.model_reasoning import ModelReasoning
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.messages import AIMessageChunk, AIMessage, SystemMessage, HumanMessage, ToolMessage
from langchain.agents.middleware import ToolRetryMiddleware, ModelRetryMiddleware
from langchain.agents.structured_output import ToolStrategy
from jsonschema import Draft202012Validator, ValidationError as JsonSchemaValidationError
from pydantic import BaseModel

from app.application.adapters.mcp_client_tool import McpClientTool
from app.application.services.dto.agent import (
    AddAgentPlaybookDto,
    AddAgentToolDto,
    AgentDto,
    AskAgentDto,
    CreateAgentDto,
    UpdateAgentDto,
)
from app.application.services.dto.base import CreatedDto, ListDto, Result
from app.application.services.dto.task import unwrap_output_schema
from app.application.services.dto.chat import ChatModelDto
from app.application.services.dto.playbook import AgentPlaybookDto, PlaybookDto
from app.application.services.user_mcp_tool import UserMcpToolServerService
from app.domain.entities.agent import Agent
from app.domain.entities.agent_playbook import AgenPlaybook
from app.domain.entities.agent_tool import AgentTool
from app.domain.entities.model import Model
from app.domain.entities.user import User
from app.domain.enums.ai_tool import AiToolType
from app.domain.exception import ForbiddenException, NotFoundException, AlreadyExistException, ValidationException
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork
from app.application.services.agents.agent_middleware import (
    LoggingMiddleware,
    PlaybookMiddleware,
    SelectToolMiddleware,
    clear_run_context,
    set_run_context,
)

trace_logger = logging.getLogger("app.agent.logging")
ROLE_MAP = {"human": "user", "ai": "assistant", "system": "system", "tool": "tool"}


class AgentService:
    def __init__(
            self,
            user_repo: Repository[User],
            agent_repo: Repository[Agent],
            agent_tool_repo: Repository[AgentTool],
            model_repo: Repository[Model],
            playbook_repo: Repository[Playbook],
            agent_playbook_repo: Repository[AgenPlaybook],
            user_mcp_service: UserMcpToolServerService,
            mcp_client_tools: McpClientTool,
            ai_tool_service: AiToolService,
            ai_provider_key_service: AiProviderKeyService,
            chat_session: ChatTemporalSession,
            agent_hierarchy_adapter: AgentHierarchyAdapter,
            uow: UnitOfWork) -> None:
        self._user_repo = user_repo
        self._agent_repo = agent_repo
        self._model_repo = model_repo
        self._user_mcp_service = user_mcp_service
        self._agent_tool_repo = agent_tool_repo
        self._mcp_client_tools = mcp_client_tools
        self._ai_tool_service = ai_tool_service
        self._chat_session = chat_session
        self._ai_provider_key_service = ai_provider_key_service
        self._playbook_repo = playbook_repo
        self._agent_playbook_repo = agent_playbook_repo
        self._agent_hierarchy_adp = agent_hierarchy_adapter
        self._uow = uow

    def _get_owned_agent(self, agent_id: UUID, user_id: UUID, is_sub_agent: bool = False) -> Agent:
        agent = self._agent_repo.get(agent_id)
        if agent is None:
            raise NotFoundException(
                "SUB_AGENT_NOT_FOUND" if is_sub_agent else "AGENT_NOT_FOUND",
                "agent est introuvable")
        if agent.user_id != user_id:
            raise ForbiddenException("SUB_AGENT_USER_FORBIDDEN" if is_sub_agent else "AGENT_USER_FORBIDDEN")
        return agent

    def get_agent(self, agent_id: str, user_id: str | None = None) -> Result[AgentDto]:
        try:
            agent = self._agent_repo.get(UUID(agent_id))

            if agent is None:
                raise NotFoundException(
                    "AGENT_NOT_FOUND", "agent est introuvable")
            if user_id is not None and agent.user_id != UUID(user_id):
                raise ForbiddenException("AGENT_USER_FORBIDDEN")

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

    def register_agent(self, input: CreateAgentDto) -> Result[CreatedDto]:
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

            self._validate_agent_output_schema(input.output_schema)
            new_agent = Agent(
                user_id,
                input.name,
                model.id,
                input.instruction,
                output_schema=input.output_schema,
            )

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
            if agent.user_id != user_id:
                raise ForbiddenException("AGENT_USER_FORBIDDEN")

            if input.name is not None:
                agent.set_name(input.name)

            # verify if tool exit and update to allowed tool
            if input.allowed_tools_provided or input.allowed_tools is not None:
                agent.set_allowed_tools(input.allowed_tools)

            if input.instruction_provided or input.instruction is not None:
                agent.set_instruction(input.instruction)
            if input.output_schema_provided or input.output_schema is not None:
                self._validate_agent_output_schema(input.output_schema)
                agent.set_output_schema(input.output_schema)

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

            if agent.user_id != UUID(user_id):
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

            isSysTool = input.type == AiToolType.CODE_INTERPRETOR or input.type == AiToolType.WEB_SEARCH

            query = Query(
                conditions=(
                    Condition("agent_id", Comparator.EQUAL, agent_id),
                    Condition("tool_id", Comparator.EQUAL, input.type.value if isSysTool else input.tool_id),
                )
            )
            agent_tools = self._agent_tool_repo.get_all(query)
            if len(agent_tools.items) > 0:
                raise AlreadyExistException("AGENT_TOOL_ALREADY_ADDED", "l'outils est deja ajoute")

            tool = AgentTool(
                agent_id=agent_id,
                tool_id="",
                tool_type=AiToolType.WEB_SEARCH
            )
            if isSysTool:
                tool = AgentTool(
                    agent_id=tool.agent_id,
                    tool_id=input.type.value,
                    tool_type=input.type
                )
            else:
                mcp_server = self._user_mcp_service.get_user_mcp_server(
                    input.tool_id, input.user_id).get_or_throw()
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

            if agent.user_id != UUID(user_id):
                raise ForbiddenException("AGENT_USER_FORBIDDEN")

            tool = self._agent_tool_repo.get(UUID(id))
            if tool is None:
                raise NotFoundException(
                    "AGENT_TOOL_NOT_FOUND", "le tool du model est introuvable")

            if tool.agent_id != UUID(agent_id):
                raise ForbiddenException(
                    "DELETE_TOOL_AGENT_FORBIDDEN", "the tool is not bellow the agent")

            self._agent_tool_repo.delete(id)
            self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e) 

    def add_playbook(self, input: AddAgentPlaybookDto) -> Result[None]:
        try:
            self._get_owned_agent(input.agent_id, input.user_id)

            playbook = self._playbook_repo.get(input.playbook_id)
            if playbook is None:
                raise NotFoundException("PLAYBOOK_NOT_FOUND", "le playbook est introuvable")
            if playbook.user_id != input.user_id:
                raise ForbiddenException("PLAYBOOK_USER_FORBIDDEN")

            query = Query(
                conditions=(
                    Condition(field="agent_id", operator=Comparator.EQUAL, value=input.agent_id),
                    Condition(field="playbook_id", operator=Comparator.EQUAL, value=input.playbook_id),
                )
            )
            if self._agent_playbook_repo.exists(query):
                raise AlreadyExistException(
                    "AGENT_PLAYBOOK_ALREADY_ADDED", "le playbook est deja attache a l'agent")

            link = AgenPlaybook(agent_id=input.agent_id, playbook_id=input.playbook_id)
            self._agent_playbook_repo.create(link)
            self._uow.commit()

            trace_logger.info(
                "agent.playbook.added",
                extra={
                    "event": "agent.playbook.added",
                    "agent_id": str(input.agent_id),
                    "playbook_id": str(input.playbook_id),
                    "agent_playbook_id": str(link.id),
                },
            )
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def remove_playbook(self, user_id: UUID, agent_playbook_id: UUID) -> Result[None]:
        try:
            link = self._agent_playbook_repo.get(agent_playbook_id)
            if link is None:
                raise NotFoundException("AGENT_PLAYBOOK_NOT_FOUND", "le lien agent/playbook est introuvable")

            self._get_owned_agent(link.agent_id, user_id)

            self._agent_playbook_repo.delete(str(link.id))
            self._uow.commit()

            trace_logger.info(
                "agent.playbook.removed",
                extra={
                    "event": "agent.playbook.removed",
                    "agent_id": str(link.agent_id),
                    "playbook_id": str(link.playbook_id),
                    "agent_playbook_id": str(link.id),
                },
            )
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def add_sub_agent(self, agent_id: UUID, sub_agent_id: UUID, user_id: UUID) -> Result[None]:
        try:
            agent = self._get_owned_agent(agent_id, user_id)
            self._get_owned_agent(sub_agent_id, user_id, True)

            if self._would_create_sub_agent_cycle(agent_id, sub_agent_id):
                raise ValidationException("SUB_AGENT_CYCLE", "la relation creerait un cycle")

            agent.add_sub_agent_id(sub_agent_id)
            self._agent_repo.update(agent)
            self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def _would_create_sub_agent_cycle(self, agent_id: UUID, sub_agent_id: UUID) -> bool:
        pending = [sub_agent_id]
        visited: set[UUID] = set()
        while pending:
            current_id = pending.pop()
            if current_id == agent_id:
                return True
            if current_id in visited:
                continue
            visited.add(current_id)
            current = self._agent_repo.get(current_id)
            if current is not None:
                pending.extend(current.sub_agent_ids)
        return False

    def remove_sub_agent(self, agent_id: UUID, sub_agent_id: UUID, user_id: UUID) -> Result[None]:
        try:
            agent = self._get_owned_agent(agent_id, user_id)
            self._get_owned_agent(sub_agent_id, user_id, True)

            agent.remove_sub_agent_id(sub_agent_id)
            self._agent_repo.update(agent)
            self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def display_agent_team(self, agent_id: UUID, user_id: UUID) -> Result[ListDto[AgentHierarchyDto]]:
        try:
            self._get_owned_agent(agent_id, user_id)
            result = self._agent_hierarchy_adp.list(agent_id)
            return Result.success(ListDto(result, len(result)))
        except Exception as e:
            return Result.fail(e)

    def list_tool_functions(
        self,
        tool_id: UUID,
        agent_id: UUID,
        user_id: UUID,
    ) -> Result[ListDto[dict[str, Any]]]:
        try:
            agent = self._get_owned_agent(agent_id, user_id)
            agent_tool = self._agent_tool_repo.get(tool_id)
            if agent_tool is None:
                raise NotFoundException("AGENT_TOOL_NOT_FOUND", "mcp tool est introuvable")
            if agent_tool.agent_id != agent_id:
                raise ForbiddenException("AGENT_TOOL_AGENT_FORBIDDEN")

            if agent_tool.tool_type == AiToolType.MCP_SERVER:
                self._user_mcp_service.get_user_mcp_server(
                    agent_tool.tool_id,
                    str(agent.user_id),
                ).get_or_throw()
            tools = self._ai_tool_service.list_tools(
                selections=[
                    ToolSelectionDto(agent_tool.tool_id, agent_tool.tool_type)
                ]
            ).get_or_throw()
            if not tools:
                raise NotFoundException("AGENT_TOOL_FUNCTIONS_NOT_FOUND", "le catalogue d'outils est indisponible")

            catalog: list[dict[str, Any]] = []
            for tool in tools:
                if isinstance(tool, Tool):
                    catalog.extend(tool.list_tool())
                else:
                    catalog.append({
                        "name": tool.name,
                        "description": tool.description,
                    })
            return Result.success(ListDto(items=catalog, total=len(catalog)))

        except Exception as e:
            return Result.fail(e)

    def get_agent_playbooks(self, agent_id: UUID, user_id: UUID) -> Result[ListDto[AgentPlaybookDto]]:
        try:
            self._get_owned_agent(agent_id, user_id)

            query = Query(
                conditions=(
                    Condition(field="agent_id", operator=Comparator.EQUAL, value=agent_id),
                )
            )
            links = self._agent_playbook_repo.get_all(query).items
            playbooks = {
                str(p.id): PlaybookDto.from_model(p)
                for p in self._playbook_repo.get_many_by_ids([str(link.playbook_id) for link in links])
            }

            items = [
                AgentPlaybookDto(
                    id=str(link.id),
                    agent_id=str(link.agent_id),
                    playbook=playbooks[str(link.playbook_id)],
                )
                for link in links
                if str(link.playbook_id) in playbooks
            ]
            return Result.success(ListDto(items=items, total=len(items)))
        except Exception as e:
            return Result.fail(e)

    def _prepare_agent(
        self,
        ask: AskAgentDto,
        response_format: Any = None,
        agent_path: tuple[UUID, ...] | None = None,
    ):
        if agent_path is None:
            agent_path = (ask.agent_id,)
        elif not agent_path or agent_path[-1] != ask.agent_id:
            raise ValidationException("SUB_AGENT_PATH_INVALID", "chemin des sous-agents invalide")

        run_context = {
            "agent_id": str(ask.agent_id),
            "session_id": ask.session_id,
            "run_id": str(uuid4()),
        }
        set_run_context(**run_context)
        history = self._chat_session.get_conversation_session(ask.session_id)
        agent_entity = self._agent_repo.get(ask.agent_id)
        if agent_entity is None:
            raise NotFoundException("AGENT_NOT_FOUND", "agent est introuvable")
        if response_format is None:
            response_format = self._agent_response_format(agent_entity.output_schema)
        else:
            self._validate_agent_output_schema(agent_entity.output_schema)
        agent_info = self.get_agent(str(ask.agent_id)).get_or_throw()
        provider_key = self._ai_provider_key_service.get_api_key(
            str(agent_info.provider_key_id)).get_or_throw()
        tools = self._ai_tool_service.list_tools([
            ToolSelectionDto(tool_id=tool.tool_id, tool_type=tool.tool_type) for tool in agent_info.tools
        ]).get_or_throw()
        sub_agents: list[Agent] = []
        for sub_agent_id in agent_entity.sub_agent_ids:
            if sub_agent_id in agent_path:
                trace_logger.warning(
                    "agent.subagent.cycle_skipped",
                    extra={
                        "event": "agent.subagent.cycle_skipped",
                        "agent_id": str(agent_entity.id),
                        "sub_agent_id": str(sub_agent_id),
                    },
                )
                continue
            sub_agent = self._agent_repo.get(sub_agent_id)
            if sub_agent is None or sub_agent.user_id != agent_entity.user_id:
                trace_logger.warning(
                    "agent.subagent.unavailable",
                    extra={
                        "event": "agent.subagent.unavailable",
                        "agent_id": str(agent_entity.id),
                        "sub_agent_id": str(sub_agent_id),
                    },
                )
                continue
            sub_agents.append(sub_agent)

        if sub_agents:
            def prepare_sub_agent(
                sub_ask: AskAgentDto,
                sub_response_format: Any = None,
            ):
                if sub_ask.agent_id in agent_path:
                    raise ValidationException(
                        "SUB_AGENT_CYCLE",
                        "une boucle de sous-agents a ete detectee",
                    )
                return self._prepare_agent(
                    sub_ask,
                    sub_response_format,
                    (*agent_path, sub_ask.agent_id),
                )

            tools.append(
                SubAgentTool(
                    agent_repo=self._agent_repo,
                    user_id=agent_entity.user_id,
                    sub_agents=sub_agents,
                    session_id=ask.session_id,
                    parent_run_context=run_context,
                    call_prepare_agent=prepare_sub_agent,
                )
            )

        reasoning = agent_info.model_params.reasoning
        model = init_chat_model(
            model=agent_info.model_name,
            api_key=provider_key.api_key,
            temperature=agent_info.model_params.temperature,
            timeout=agent_info.model_params.timeout,
            max_tokens=agent_info.model_params.max_tokens,
            reasoning_effort=None if reasoning == ModelReasoning.NONE else reasoning,
        )

        agent = create_agent(
            name=agent_info.name,
            model=model,
            tools=tools,
            response_format=response_format,
            middleware=[
                SelectToolMiddleware(agent_entity.allowed_tools),
                ToolRetryMiddleware(
                    max_retries=3,
                    backoff_factor=2.0,
                    initial_delay=1.0,
                    max_delay=60.0,
                    on_failure="continue"
                ),
                ModelRetryMiddleware(
                    max_retries=3,
                    backoff_factor=2.0,
                    initial_delay=1.0
                ),
                LoggingMiddleware(),
                PlaybookMiddleware(
                    agent_id=ask.agent_id,
                    playbook_repo=self._playbook_repo,
                    agent_playbook_repo=self._agent_playbook_repo,
                )
            ]
        )

        if not history and agent_info.instruction:
            history.append(SystemMessage(agent_info.instruction))

        history.append(ask.message)

        # role map can break if langchain make an update
        payload = {
            "messages": [{"role": ROLE_MAP.get(msg.type, msg.type), "content": msg.content} for msg in history]
        }

        return agent, history, payload, run_context

    @staticmethod
    def _extract_text(content) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "".join(
                block.get("text", "")
                for block in content
                if isinstance(block, dict) and block.get("type") == "text"
            )
        return ""

    @staticmethod
    def _validate_agent_output_schema(output_schema: dict | None) -> dict | None:
        if output_schema is None:
            return None
        if not isinstance(output_schema, dict):
            raise ValidationException(
                "AGENT_OUTPUT_SCHEMA_INVALID",
                "output_schema doit etre un objet JSON",
            )
        schema = unwrap_output_schema(output_schema)
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValidationException(
                "AGENT_OUTPUT_SCHEMA_INVALID",
                "output_schema doit etre un JSON Schema de type object",
            )
        try:
            Draft202012Validator.check_schema(schema)
        except JsonSchemaValidationError as e:
            raise ValidationException(
                "AGENT_OUTPUT_SCHEMA_INVALID",
                f"output_schema invalide: {e.message}",
            ) from e
        return schema

    @classmethod
    def _agent_response_format(cls, output_schema: dict | None) -> ToolStrategy | None:
        schema = cls._validate_agent_output_schema(output_schema)
        if schema is None:
            return None
        strategy_schema = schema
        if (
            output_schema is not None
            and "name" in output_schema
            and "schema" in output_schema
            and "type" not in output_schema
        ):
            strategy_schema = {
                **schema,
                "title": schema.get("title") or output_schema["name"],
            }
        return ToolStrategy(strategy_schema)

    @staticmethod
    def _normalize_agent_output(value: Any, schema: dict) -> dict:
        if isinstance(value, BaseModel):
            value = value.model_dump()
        if not isinstance(value, dict):
            raise ValidationException(
                "AGENT_OUTPUT_INVALID",
                "La sortie de l'agent n'est pas un objet JSON",
            )
        try:
            Draft202012Validator(schema).validate(value)
        except JsonSchemaValidationError as e:
            raise ValidationException(
                "AGENT_OUTPUT_SCHEMA_MISMATCH",
                f"Sortie invalide selon output_schema: {e.message}",
            ) from e
        return value

    def _extract_agent_output(self, result: dict[str, Any], schema: dict) -> dict:
        structured = result.get("structured_response")
        if structured is None:
            last_ai = next(
                (message for message in reversed(result.get("messages", [])) if isinstance(message, AIMessage)),
                None,
            )
            content = self._extract_text(last_ai.content) if last_ai else ""
            try:
                structured = json.loads(content)
            except json.JSONDecodeError as e:
                raise ValidationException(
                    "AGENT_OUTPUT_INVALID",
                    "La sortie structuree est absente et le texte de l'agent n'est pas du JSON",
                ) from e
        return self._normalize_agent_output(structured, schema)

    @staticmethod
    def _tool_usage_from_messages(messages: list[Any]) -> list[dict[str, Any]]:
        calls_by_id: dict[str, dict[str, Any]] = {}
        tool_usage: list[dict[str, Any]] = []

        for message in messages:
            if isinstance(message, (AIMessage, AIMessageChunk)):
                for call in message.tool_calls:
                    call_id = call.get("id")
                    usage = {
                        "tool_name": call["name"],
                        "arguments": call.get("args") or {},
                    }
                    if call_id:
                        calls_by_id[call_id] = usage
                    tool_usage.append({**usage, "status": "started"})
            elif isinstance(message, ToolMessage):
                usage = calls_by_id.get(message.tool_call_id, {
                    "tool_name": message.name or "unknown",
                    "arguments": {},
                })
                tool_usage.append({
                    **usage,
                    "result": message.content,
                    "status": "error" if message.status == "error" else "completed",
                })

        return tool_usage

    def run_agent(self, ask: AskAgentDto) -> Result[ChatModelDto]:
        try:
            agent_entity = self._agent_repo.get(ask.agent_id)
            if agent_entity is None:
                raise NotFoundException("AGENT_NOT_FOUND", "agent est introuvable")
            output_schema = self._validate_agent_output_schema(agent_entity.output_schema)
            agent, history, payload, run_context = self._prepare_agent(ask)

            result = agent.invoke(payload, context=run_context)  # type: ignore

            messages = result.get("messages", [])
            last_ai = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
            response: Any = last_ai.content if last_ai else ""
            history_content = response
            if output_schema is not None:
                response = self._extract_agent_output(result, output_schema)
                history_content = json.dumps(response, ensure_ascii=False)
            usage = getattr(last_ai, "usage_metadata", None) if last_ai else None

            history.append(AIMessage(content=history_content))
            session_id = self._chat_session.save_session(ask.session_id, history)

            return Result.success(ChatModelDto(
                response=response,
                session_id=session_id,
                usage_info=usage,
                tool_usage=self._tool_usage_from_messages(messages)
            ))
        except Exception as e:
            trace_logger.exception(
                "agent.run.failed",
                extra={
                    "event": "agent.run.failed",
                    "agent_id": str(ask.agent_id),
                    "session_id": ask.session_id,
                    "error_type": type(e).__name__,
                },
            )
            return Result.fail(e)
        finally:
            clear_run_context()

    @staticmethod
    def _normalize_structured_output(value: Any, schema: dict) -> dict:
        if isinstance(value, BaseModel):
            value = value.model_dump()
        if not isinstance(value, dict):
            raise ValidationException("TASK_OUTPUT_INVALID", "La sortie de l'agent n'est pas un objet JSON")
        try:
            Draft202012Validator(schema).validate(value)
        except JsonSchemaValidationError as e:
            raise ValidationException(
                "TASK_OUTPUT_SCHEMA_MISMATCH",
                f"Sortie invalide selon output_schema: {e.message}",
            ) from e
        return value

    def run_task(self, task: Task) -> Result[dict]:
        """Run the task's agent with a structured output constrained by task.output_schema."""
        try:
            schema = unwrap_output_schema(task.output_schema)
            if not isinstance(schema, dict) or schema.get("type") != "object":
                raise ValidationException(
                    "TASK_OUTPUT_SCHEMA_INVALID",
                    "output_schema doit etre un JSON Schema de type object",
                )
            try:
                Draft202012Validator.check_schema(schema)
            except JsonSchemaValidationError as e:
                raise ValidationException(
                    "TASK_OUTPUT_SCHEMA_INVALID",
                    f"output_schema invalide: {e.message}",
                ) from e

            strategy_schema = schema
            if task.output_schema is not schema and "name" in task.output_schema:
                strategy_schema = {**schema, "title": schema.get("title") or task.output_schema["name"]}

            ask = AskAgentDto(
                agent_id=task.agent_id,
                message=HumanMessage(json.dumps(task.input or {}, ensure_ascii=False)),
                session_id=f"task:{task.id}:{uuid4()}",
            )
            agent, _, payload, run_context = self._prepare_agent(
                ask,
                response_format=ToolStrategy(strategy_schema),
            )
            result = agent.invoke(payload, context=run_context)  # type: ignore

            structured = result.get("structured_response")
            if structured is None:
                last_ai = next(
                    (m for m in reversed(result.get("messages", [])) if isinstance(m, AIMessage)),
                    None,
                )
                content = self._extract_text(last_ai.content) if last_ai else ""
                try:
                    structured = json.loads(content)
                except json.JSONDecodeError as e:
                    raise ValidationException(
                        "TASK_OUTPUT_INVALID",
                        "La sortie structuree est absente et le texte de l'agent n'est pas du JSON",
                    ) from e

            return Result.success(self._normalize_structured_output(structured, schema))
        except Exception as e:
            trace_logger.exception(
                "task.run.failed",
                extra={
                    "event": "task.run.failed",
                    "task_id": str(task.id),
                    "agent_id": str(task.agent_id),
                    "error_type": type(e).__name__,
                },
            )
            return Result.fail(e)
        finally:
            clear_run_context()

    def run_agent_stream(self, ask: AskAgentDto) -> Iterator[ChatModelDto]:
        agent_entity = self._agent_repo.get(ask.agent_id)
        if agent_entity is None:
            raise NotFoundException("AGENT_NOT_FOUND", "agent est introuvable")
        output_schema = self._validate_agent_output_schema(agent_entity.output_schema)
        try:
            agent, history, payload, run_context = self._prepare_agent(ask)
        except Exception:
            clear_run_context()
            raise
        if output_schema is not None:
            try:
                result = agent.invoke(payload, context=run_context)  # type: ignore
                messages = result.get("messages", [])
                last_ai = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
                response = self._extract_agent_output(result, output_schema)
                history.append(AIMessage(content=json.dumps(response, ensure_ascii=False)))
                session_id = self._chat_session.save_session(ask.session_id, history)
                yield ChatModelDto(
                    response=response,
                    session_id=session_id,
                    usage_info=getattr(last_ai, "usage_metadata", None) if last_ai else None,
                    tool_usage=self._tool_usage_from_messages(messages) or None,
                )
            except Exception:
                trace_logger.exception(
                    "agent.run.failed",
                    extra={
                        "event": "agent.run.failed",
                        "agent_id": str(ask.agent_id),
                        "session_id": ask.session_id,
                        "run_id": run_context["run_id"],
                    },
                )
                raise
            finally:
                clear_run_context()
            return

        full_text_parts: list[str] = []
        pending_tool_chunks: dict[int | str, AIMessageChunk] = {}
        tool_calls_by_id: dict[str, dict[str, Any]] = {}
        tool_usage: list[dict[str, Any]] = []
        usage = None

        try:
            for chunk, _ in agent.stream(payload, stream_mode="messages", context=run_context):  # type: ignore
                if isinstance(chunk, ToolMessage):
                    call = tool_calls_by_id.pop(chunk.tool_call_id, None)
                    if call is None:
                        call = {
                            "name": chunk.name or "unknown",
                            "args": {},
                        }
                    usage_item = {
                        "tool_name": call["name"],
                        "arguments": call.get("args") or {},
                    }
                    tool_usage.extend((
                        {**usage_item, "status": "started"},
                        {
                            **usage_item,
                            "result": chunk.content,
                            "status": "error" if chunk.status == "error" else "completed",
                        },
                    ))
                    for index, accumulated in list(pending_tool_chunks.items()):
                        if any(
                            pending_call.get("id") == chunk.tool_call_id
                            for pending_call in accumulated.tool_calls
                        ):
                            del pending_tool_chunks[index]
                    continue

                if isinstance(chunk, AIMessageChunk):
                    for call_chunk in chunk.tool_call_chunks:
                        index = call_chunk.get("index")
                        key = index if isinstance(index, (int, str)) else call_chunk.get("id")
                        if key is None:
                            continue
                        piece = AIMessageChunk(content="", tool_call_chunks=[call_chunk])
                        accumulated = pending_tool_chunks.get(key)
                        pending_tool_chunks[key] = accumulated + piece if accumulated else piece
                        for call in pending_tool_chunks[key].tool_calls:
                            if call.get("id"):
                                tool_calls_by_id[call["id"]] = call  # type: ignore
                    for call in chunk.tool_calls:
                        if call.get("id"):
                            tool_calls_by_id[call["id"]] = call  # type: ignore
                elif isinstance(chunk, AIMessage):
                    for call in chunk.tool_calls:
                        if call.get("id"):
                            tool_calls_by_id[call["id"]] = call  # type: ignore

                # Ignorer chunk of tools
                if not isinstance(chunk, (AIMessageChunk, AIMessage)):
                    trace_logger.debug(
                        "agent.tool.message",
                        extra={
                            "event": "agent.tool.message",
                            "agent_id": run_context["agent_id"],
                            "session_id": run_context["session_id"],
                            "run_id": run_context["run_id"],
                            "chunk_type": type(chunk).__name__,
                        },
                    )
                    continue

                chunk_text = self._extract_text(chunk.content)
                if chunk_text:
                    full_text_parts.append(chunk_text)
                    yield ChatModelDto(
                        response=chunk_text,
                        session_id=ask.session_id,
                        usage_info=None,
                        tool_usage=None
                    )

                if getattr(chunk, "usage_metadata", None):
                    usage = chunk.usage_metadata

            full_content = "".join(full_text_parts)
            history.append(AIMessage(content=full_content))
            session_id = self._chat_session.save_session(ask.session_id, history)

            if usage or tool_usage:
                yield ChatModelDto(
                    response="",
                    session_id=session_id,
                    usage_info=usage,
                    tool_usage=tool_usage or None
                )
        except Exception:
            trace_logger.exception(
                "agent.run.failed",
                extra={
                    "event": "agent.run.failed",
                    "agent_id": run_context["agent_id"],
                    "session_id": run_context["session_id"],
                    "run_id": run_context["run_id"],
                },
            )
            raise
        finally:
            clear_run_context()
