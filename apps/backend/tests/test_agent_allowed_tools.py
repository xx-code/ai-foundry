from typing import Any, cast
from uuid import uuid4

from langchain.agents.middleware import ModelRequest, ModelResponse, ToolCallRequest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, Tool
from langgraph.prebuilt.tool_node import ToolRuntime

from app.application.services.agents.agent_middleware import SelectToolMiddleware
from app.api.schemas.agent import UpdateAgentRequest
from app.domain.entities.agent import Agent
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
