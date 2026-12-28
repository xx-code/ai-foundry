from typing import Any, cast
from uuid import uuid4

from langchain.agents.middleware import ModelRequest, ModelResponse, ToolCallRequest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, Tool
from langgraph.prebuilt.tool_node import ToolRuntime

from app.api.schemas.agent import UpdateAgentRequest
from app.application.services.agents.agent_middleware import (
    PlaybookMiddleware,
    SelectToolMiddleware,
)
from app.application.services.agents.agent_tool import SubAgentTool
from app.domain.entities.agent import Agent
from app.domain.entities.agent_playbook import AgenPlaybook
from app.domain.entities.playbook import Playbook
from app.domain.repositories.repository import Repository
from app.infra.persistence.sqlalchemy.models.agent import AgentModel


def _tool(name: str) -> Tool:
    def invoke(value: str) -> str:
        return value

    return Tool.from_function(func=invoke, name=name, description=f"{name} tool")


def _request(*tools: BaseTool) -> ModelRequest[Any]:
    request_tools: list[BaseTool | dict[str, Any]] = []
    request_tools.extend(tools)
    return ModelRequest(
        model=cast(BaseChatModel, object()),
        messages=[],
        tools=request_tools,
    )


def test_agent_model_round_trips_allowed_tool_names():
    agent = Agent(
        id=uuid4(),
        user_id=uuid4(),
        name="agent",
        model_id=uuid4(),
        allowed_tools=["search", "calculator"],
    )

    model = AgentModel.from_domain(agent)
    restored = model.to_domain()

    assert model.allowed_tools == ["search", "calculator"]
    assert restored.allowed_tools == ["search", "calculator"]


def test_agent_model_preserves_none_as_unrestricted():
    agent = Agent(
        id=uuid4(),
        user_id=uuid4(),
        name="agent",
        model_id=uuid4(),
    )

    assert AgentModel.from_domain(agent).to_domain().allowed_tools is None


def test_update_request_distinguishes_omitted_and_explicit_null_allowlists():
    omitted = UpdateAgentRequest().to_domain(agent_id=str(uuid4()), user_id=str(uuid4()))
    cleared = UpdateAgentRequest(allowed_tools=None).to_domain(
        agent_id=str(uuid4()),
        user_id=str(uuid4()),
    )

    assert not omitted.allowed_tools_provided
    assert cleared.allowed_tools_provided


def test_select_tool_middleware_filters_model_tools_and_empty_allowlist():
    search = _tool("search")
    calculator = _tool("calculator")
    request = _request(search, calculator)
    captured: list[ModelRequest[Any]] = []

    SelectToolMiddleware(["search"]).wrap_model_call(
        request,
        lambda filtered_request: (
            captured.append(filtered_request) or ModelResponse(result=[])
        ),
    )
    SelectToolMiddleware([]).wrap_model_call(
        request,
        lambda filtered_request: (
            captured.append(filtered_request) or ModelResponse(result=[])
        ),
    )

    assert captured[0].tools == [search]
    assert captured[1].tools == []


def test_select_tool_middleware_allows_all_when_allowlist_is_none():
    search = _tool("search")
    request = _request(search)
    captured: list[ModelRequest[Any]] = []

    SelectToolMiddleware(None).wrap_model_call(
        request,
        lambda model_request: (
            captured.append(model_request) or ModelResponse(result=[])
        ),
    )

    assert captured == [request]


def test_select_tool_middleware_rejects_disallowed_tool_execution():
    blocked_tool = _tool("private")
    request = ToolCallRequest(
        tool_call={"name": "private", "args": {"value": "secret"}, "id": "call-1"},
        tool=blocked_tool,
        state={},
        runtime=cast(ToolRuntime, object()),
    )
    handler_called = False

    def handler(tool_request: ToolCallRequest) -> ToolMessage:
        nonlocal handler_called
        assert tool_request.tool is blocked_tool
        handler_called = True
        return ToolMessage(content="should not run", tool_call_id="call-1")

    response = SelectToolMiddleware(["search"]).wrap_tool_call(request, handler)

    assert isinstance(response, ToolMessage)
    assert response.status == "error"
    assert response.tool_call_id == "call-1"
    assert not handler_called


def test_select_tool_middleware_preserves_subagent_tool_with_allowlist():
    subagent_tool = SubAgentTool(
        agent_repo=cast(Repository[Agent], object()),
        user_id=uuid4(),
        sub_agents=[],
        session_id="session",
        parent_run_context={},
        call_prepare_agent=lambda ask, response_format: (None, [], {}, {}),
    )
    request = _request(subagent_tool)
    captured: list[ModelRequest[Any]] = []

    SelectToolMiddleware(["search"]).wrap_model_call(
        request,
        lambda filtered_request: (
            captured.append(filtered_request) or ModelResponse(result=[])
        ),
    )

    assert captured[0].tools == [subagent_tool]

    tool_request = ToolCallRequest(
        tool_call={
            "name": subagent_tool.name,
            "args": {"sub_agent_id": str(uuid4()), "task": "delegate"},
            "id": "call-subagent",
        },
        tool=subagent_tool,
        state={},
        runtime=cast(ToolRuntime, object()),
    )
    handler_called = False

    def handler(_: ToolCallRequest) -> ToolMessage:
        nonlocal handler_called
        handler_called = True
        return ToolMessage(content="delegated", tool_call_id="call-subagent")

    response = SelectToolMiddleware(["search"]).wrap_tool_call(tool_request, handler)

    assert isinstance(response, ToolMessage)
    assert handler_called

    similarly_named_tool = _tool(subagent_tool.name)
    similarly_named_request = ToolCallRequest(
        tool_call={
            "name": similarly_named_tool.name,
            "args": {"value": "delegate"},
            "id": "call-not-subagent",
        },
        tool=similarly_named_tool,
        state={},
        runtime=cast(ToolRuntime, object()),
    )
    similarly_named_response = SelectToolMiddleware(["search"]).wrap_tool_call(
        similarly_named_request,
        handler,
    )

    assert isinstance(similarly_named_response, ToolMessage)
    assert similarly_named_response.status == "error"


def test_select_tool_middleware_preserves_playbook_loader_with_allowlist():
    playbook_middleware = PlaybookMiddleware(
        agent_id=uuid4(),
        playbook_repo=cast(Repository[Playbook], object()),
        agent_playbook_repo=cast(Repository[AgenPlaybook], object()),
    )
    load_playbook = playbook_middleware.tools[0]
    request = _request(load_playbook)
    captured: list[ModelRequest[Any]] = []

    SelectToolMiddleware(["search"]).wrap_model_call(
        request,
        lambda filtered_request: (
            captured.append(filtered_request) or ModelResponse(result=[])
        ),
    )

    assert captured[0].tools == [load_playbook]

    tool_request = ToolCallRequest(
        tool_call={
            "name": load_playbook.name,
            "args": {"playbook": "Example"},
            "id": "call-playbook",
        },
        tool=load_playbook,
        state={},
        runtime=cast(ToolRuntime, object()),
    )
    handler_called = False

    def handler(_: ToolCallRequest) -> ToolMessage:
        nonlocal handler_called
        handler_called = True
        return ToolMessage(content="playbook loaded", tool_call_id="call-playbook")

    response = SelectToolMiddleware(["search"]).wrap_tool_call(tool_request, handler)

    assert isinstance(response, ToolMessage)
    assert handler_called
