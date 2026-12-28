from typing import cast
from uuid import UUID, uuid4

import pytest
from langchain_core.messages import AIMessage
from langchain_core.tools import ToolException
from langchain_core.tools import Tool as LangChainTool

from app.application.adapters.chat_temporal_session import ChatTemporalSession
from app.application.adapters.mcp_client_tool import McpClientTool
from app.application.services.ai_provider_key import AiProviderKeyService
from app.application.services.ai_tool import AiToolService
from app.application.services.agents.agent import AgentService
from app.application.services.agents.agent_tool import SubAgentTool
from app.application.services.dto.ai_tool import ToolSelectionDto
from app.application.services.dto.base import Result
from app.application.services.dto.user_mcp_tool import UserMcpServerCredDto, UserMcpServerDto
from app.application.services.user_mcp_tool import UserMcpToolServerService
from app.domain.entities.agent import Agent
from app.domain.entities.agent_tool import AgentTool
from app.domain.entities.agent_playbook import AgenPlaybook
from app.domain.entities.model import Model
from app.domain.entities.playbook import Playbook
from app.domain.entities.user import User
from app.domain.enums.ai_tool import AiToolType
from app.domain.enums.mcp_client import McpClientApp
from app.domain.exception import ValidationException
from app.domain.repositories.repository import Repository
from app.infra.adapters.agent_hierarchy import RepositoryAgentHierarchyAdapter
from app.infra.persistence.sqlalchemy.models.agent import AgentModel
from app.infra.tools.demo_mcp import DemoMcpClientTool
from langchain_core.tools import BaseTool


class _AgentRepository:
    def __init__(self, agents: list[Agent]) -> None:
        self.agents = {agent.id: agent for agent in agents}
        self.updated: list[UUID] = []

    def get(self, agent_id: UUID) -> Agent | None:
        return self.agents.get(agent_id)

    def update(self, agent: Agent) -> Agent:
        self.updated.append(agent.id)
        self.agents[agent.id] = agent
        return agent

    def delete(self, agent_id: str) -> None:
        self.agents.pop(UUID(agent_id), None)


class _UnitOfWork:
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        pass


def _service(
    agent_repo: Repository[Agent],
    *,
    agent_tool_repo: Repository[AgentTool] | None = None,
    user_mcp_service: UserMcpToolServerService | None = None,
    ai_tool_service: AiToolService | None = None,
) -> AgentService:
    return AgentService(
        user_repo=cast(Repository[User], None),
        agent_repo=agent_repo,
        agent_tool_repo=(
            agent_tool_repo
            if agent_tool_repo is not None
            else cast(Repository[AgentTool], None)
        ),
        model_repo=cast(Repository[Model], None),
        playbook_repo=cast(Repository[Playbook], None),
        agent_playbook_repo=cast(Repository[AgenPlaybook], None),
        user_mcp_service=(
            user_mcp_service
            if user_mcp_service is not None
            else cast(UserMcpToolServerService, None)
        ),
        mcp_client_tools=cast(McpClientTool, None),
        ai_tool_service=(
            ai_tool_service
            if ai_tool_service is not None
            else cast(AiToolService, None)
        ),
        ai_provider_key_service=cast(AiProviderKeyService, None),
        chat_session=cast(ChatTemporalSession, None),
        agent_hierarchy_adapter=RepositoryAgentHierarchyAdapter(agent_repo),
        uow=_UnitOfWork(),
    )


def _agent(user_id: UUID, *, sub_agent_ids: list[UUID] | None = None) -> Agent:
    return Agent(
        id=uuid4(),
        user_id=user_id,
        name="agent",
        model_id=uuid4(),
        sub_agent_ids=sub_agent_ids,
    )


def _repository(agents: list[Agent]) -> Repository[Agent]:
    return cast(Repository[Agent], _AgentRepository(agents))


def test_agent_domain_adds_and_removes_subagent_ids():
    user_id = uuid4()
    agent = _agent(user_id)
    child_id = uuid4()

    agent.add_sub_agent_id(child_id)
    assert agent.sub_agent_ids == [child_id]
    with pytest.raises(ValidationException):
        agent.add_sub_agent_id(child_id)
    with pytest.raises(ValidationException):
        agent.add_sub_agent_id(agent.id)

    agent.remove_sub_agent_id(child_id)
    assert agent.sub_agent_ids == []


def test_agent_model_round_trips_subagent_ids_as_json_strings():
    child_id = uuid4()
    agent = _agent(uuid4(), sub_agent_ids=[child_id])

    model = AgentModel.from_domain(agent)
    restored = model.to_domain()

    assert model.sub_agent_ids == [str(child_id)]
    assert restored.sub_agent_ids == [child_id]


def test_subagent_updates_persist_and_reject_cycles():
    user_id = uuid4()
    parent = _agent(user_id)
    child = _agent(user_id)
    repository = _AgentRepository([parent, child])
    service = _service(cast(Repository[Agent], repository))

    service.add_sub_agent(parent.id, child.id, user_id).get_or_throw()
    assert parent.sub_agent_ids == [child.id]
    assert repository.updated == [parent.id]

    cycle_result = service.add_sub_agent(child.id, parent.id, user_id)
    assert cycle_result.is_failure
    assert child.sub_agent_ids == []

    service.remove_sub_agent(parent.id, child.id, user_id).get_or_throw()
    assert parent.sub_agent_ids == []
    assert repository.updated == [parent.id, parent.id]


def test_hierarchy_adapter_flattens_tree_without_cycles_or_foreign_agents():
    user_id = uuid4()
    root = _agent(user_id)
    child = _agent(user_id)
    grandchild = _agent(user_id)
    foreign = _agent(uuid4())
    root.add_sub_agent_id(child.id)
    child.add_sub_agent_id(grandchild.id)
    grandchild.add_sub_agent_id(root.id)
    root.add_sub_agent_id(foreign.id)
    repository = _repository([root, child, grandchild, foreign])

    team = RepositoryAgentHierarchyAdapter(repository).list(root.id)

    assert [(item.parent_agent_id, item.agent.id) for item in team] == [
        (root.id, child.id),
        (child.id, grandchild.id),
    ]


def test_subagent_tool_delegates_only_to_configured_agent():
    user_id = uuid4()
    child = _agent(user_id)
    asks = []

    class _CompiledAgent:
        def invoke(self, payload, *, context):
            assert payload == {}
            assert context["agent_id"] == str(child.id)
            return {"messages": [AIMessage(content="delegated response")]}

    def prepare(ask, response_format):
        assert response_format is None
        asks.append(ask)
        return _CompiledAgent(), [], {}, {
            "agent_id": str(child.id),
            "session_id": ask.session_id,
            "run_id": "child-run",
        }

    tool = SubAgentTool(
        agent_repo=_repository([child]),
        user_id=user_id,
        sub_agents=[child],
        session_id="parent-session",
        parent_run_context={
            "agent_id": str(uuid4()),
            "session_id": "parent-session",
            "run_id": "parent-run",
        },
        call_prepare_agent=prepare,
    )

    response = tool.invoke({"sub_agent_id": str(child.id), "task": "Summarize this"})

    assert response == "delegated response"
    assert asks[0].agent_id == child.id
    assert asks[0].message.content == "Summarize this"
    with pytest.raises(ToolException):
        tool._run(uuid4(), "Not allowed")


def test_subagent_tool_returns_structured_child_response_as_json():
    user_id = uuid4()
    child = _agent(user_id)

    class _CompiledAgent:
        def invoke(self, payload, *, context):
            return {"structured_response": {"answer": 42}, "messages": []}

    tool = SubAgentTool(
        agent_repo=_repository([child]),
        user_id=user_id,
        sub_agents=[child],
        session_id="parent-session",
        parent_run_context={
            "agent_id": str(uuid4()),
            "session_id": "parent-session",
            "run_id": "parent-run",
        },
        call_prepare_agent=lambda ask, response_format: (_CompiledAgent(), [], {}, {}),
    )

    response = tool.invoke({"sub_agent_id": str(child.id), "task": "Return an answer"})

    assert response == '{"answer": 42}'


def test_mcp_tool_catalog_is_exposed_and_scoped_to_its_agent():
    user_id = uuid4()
    agent = _agent(user_id)
    mcp_id = uuid4()
    association = AgentTool(
        agent_id=agent.id,
        tool_id=str(mcp_id),
        tool_type=AiToolType.MCP_SERVER,
    )
    repository = _repository([agent])

    class _AgentToolRepository:
        def get(self, tool_id: UUID) -> AgentTool | None:
            return association if tool_id == association.id else None

    class _UserMcpService(UserMcpToolServerService):
        def __init__(self) -> None:
            pass

        def get_user_mcp_server(
            self,
            id: str,
            user_id: str | None = None,
        ) -> Result[UserMcpServerDto]:
            assert id == str(mcp_id)
            assert user_id == str(agent.user_id)
            return Result.success(
                UserMcpServerDto(
                    id=id,
                    app=McpClientApp.DEMO_APP,
                    cred=UserMcpServerCredDto(api_key=None),
                )
            )

    class _AiToolService(AiToolService):
        def __init__(self) -> None:
            pass

        def list_tools(self, selections: list[ToolSelectionDto]) -> Result[list[BaseTool]]:
            assert selections[0].tool_id == str(mcp_id)
            return Result.success([DemoMcpClientTool()])

    service = _service(
        repository,
        agent_tool_repo=cast(Repository[AgentTool], _AgentToolRepository()),
        user_mcp_service=_UserMcpService(),
        ai_tool_service=_AiToolService(),
    )

    catalog = service.list_tool_functions(
        association.id,
        agent.id,
        user_id,
    ).get_or_throw()

    assert catalog.total == 1
    assert catalog.items[0]["name"] == "echo"


def test_system_tool_catalog_is_available_for_allowlist_selection():
    user_id = uuid4()
    agent = _agent(user_id)
    association = AgentTool(
        agent_id=agent.id,
        tool_id=AiToolType.WEB_SEARCH.value,
        tool_type=AiToolType.WEB_SEARCH,
    )

    class _AgentToolRepository:
        def get(self, tool_id: UUID) -> AgentTool | None:
            return association if tool_id == association.id else None

    class _AiToolService(AiToolService):
        def __init__(self) -> None:
            pass

        def list_tools(self, selections: list[ToolSelectionDto]) -> Result[list[BaseTool]]:
            assert selections[0].tool_type == AiToolType.WEB_SEARCH
            return Result.success([
                LangChainTool.from_function(
                    func=lambda query: query,
                    name="web_search",
                    description="Search the web.",
                )
            ])

    service = _service(
        _repository([agent]),
        agent_tool_repo=cast(Repository[AgentTool], _AgentToolRepository()),
        ai_tool_service=_AiToolService(),
    )

    catalog = service.list_tool_functions(
        association.id,
        agent.id,
        user_id,
    ).get_or_throw()

    assert catalog.items == [{"name": "web_search", "description": "Search the web."}]
