"""Agent middleware: playbook discovery + on-demand loading and structured tracing.

The agent receives only a catalog (title + description) of its available
playbooks. When a task matches one of them, the model calls the `load_playbook`
tool to fetch the full markdown instructions before answering.

All trace events go to `app.agent.logging` as key/value `extra` fields so the
JSON formatter in `app.infra.logging` emits them as top-level JSON fields that
can be extracted directly in Grafana/Loki (e.g. `| json | event="agent.run.end"`).
Prompt bodies and playbook markdown are intentionally never logged.
"""

import json
import logging
import time
from collections.abc import Awaitable, Callable, Mapping
from contextvars import ContextVar
from typing import Any, ClassVar
from uuid import UUID

from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    ModelRequest,
    ModelResponse,
    ToolCallRequest,
)
from langchain.messages import SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.domain.entities.agent_playbook import AgenPlaybook
from app.domain.entities.playbook import Playbook
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.domain.repositories.repository import Repository

trace_logger = logging.getLogger("app.agent.logging")

_RUN_CONTEXT: ContextVar[dict[str, Any]] = ContextVar("agent_run_context", default={})
_RUN_TIMINGS: dict[str, dict[str, float]] = {}


def set_run_context(*, agent_id: UUID | str, session_id: str, run_id: str) -> None:
    """Bind correlation ids for every middleware event emitted in this execution context."""
    _RUN_CONTEXT.set({
        "agent_id": str(agent_id),
        "session_id": session_id,
        "run_id": run_id,
    })


def clear_run_context() -> None:
    context = _RUN_CONTEXT.get()
    if context.get("run_id"):
        _RUN_TIMINGS.pop(str(context["run_id"]), None)
    _RUN_CONTEXT.set({})


def _timings_key(context: dict[str, Any]) -> str:
    return str(context.get("run_id") or id(context))


def _timings(context: dict[str, Any]) -> dict[str, float]:
    """Per-run timers; LangChain copies context between hooks, so ContextVars don't persist."""
    return _RUN_TIMINGS.setdefault(_timings_key(context), {})


class _LoadPlaybookArgs(BaseModel):
    playbook: str = Field(
        description="Exact title (name) or UUID of a playbook from the available playbooks list"
    )


class _AllowlistExemptStructuredTool(StructuredTool):
    allowlist_exempt: ClassVar[bool] = True


class PlaybookMiddleware(AgentMiddleware):
    """Inject a catalog of available playbooks and expose an on-demand loader tool."""

    def __init__(
        self,
        agent_id: UUID,
        playbook_repo: Repository[Playbook],
        agent_playbook_repo: Repository[AgenPlaybook],
    ) -> None:
        self._agent_id = agent_id
        self._playbook_repo = playbook_repo
        self._agent_playbook_repo = agent_playbook_repo
        self.tools = [
            _AllowlistExemptStructuredTool.from_function(
                func=self._load_playbook,
                coroutine=self._aload_playbook,
                name="load_playbook",
                description=(
                    "Load the full markdown instructions of one available playbook by its "
                    "title or id. Call this only when the user's task matches a playbook "
                    "description, before composing the answer."
                ),
                args_schema=_LoadPlaybookArgs,
            )
        ]

    def _get_available_playbooks(self) -> list[Playbook]:
        query = Query(
            conditions=(
                Condition(field="agent_id", operator=Comparator.EQUAL, value=self._agent_id),
            )
        )
        links = self._agent_playbook_repo.get_all(query).items
        if not links:
            return []
        return self._playbook_repo.get_many_by_ids([str(link.playbook_id) for link in links])

    def _load_playbook(self, playbook: str) -> str:
        context = _event_context(None, None)
        try:
            playbooks = self._get_available_playbooks()
        except Exception:
            trace_logger.exception(
                "agent.playbook.load_failed",
                extra={
                    "event": "agent.playbook.load_failed",
                    "requested_playbook": playbook,
                    **context,
                },
            )
            return "Unable to load playbooks right now."

        if not playbooks:
            return "No playbooks are currently available for this agent."

        key = playbook.strip()
        selected = next(
            (p for p in playbooks if str(p.id) == key or p.name.lower() == key.lower()),
            None,
        )
        if selected is None:
            names = [p.name for p in playbooks]
            trace_logger.warning(
                "agent.playbook.not_found",
                extra={
                    "event": "agent.playbook.not_found",
                    "requested_playbook": key,
                    "available_playbooks": names,
                    **context,
                },
            )
            return f"Playbook '{key}' is not available. Available playbooks: {', '.join(names)}."

        trace_logger.info(
            "agent.playbook.instruction_loaded",
            extra={
                "event": "agent.playbook.instruction_loaded",
                "playbook_id": str(selected.id),
                "playbook_name": selected.name,
                "instruction_chars": len(selected.instruction_md),
                **context,
            },
        )
        return f"# {selected.name}\n\n{selected.instruction_md}"

    async def _aload_playbook(self, playbook: str) -> str:
        return self._load_playbook(playbook)

    def before_agent(
        self, state: AgentState[Any], runtime: Runtime[None]
    ) -> dict[str, Any] | None:
        context = _event_context(state, runtime)
        try:
            playbooks = self._get_available_playbooks()
        except Exception:
            trace_logger.exception(
                "agent.playbooks.load_failed",
                extra={"event": "agent.playbooks.load_failed", **context},
            )
            return None

        if not playbooks:
            trace_logger.info("agent.playbooks.none", extra={"event": "agent.playbooks.none", **context})
            return None

        catalog = "\n".join(
            f"- {p.name} (id: {p.id}): {p.description}" for p in playbooks
        )
        content = (
            "Available playbooks (skills) for this agent:\n"
            f"{catalog}\n\n"
            "Only titles and descriptions are shown here. When a task matches one of these "
            "playbooks, call the `load_playbook` tool with its title or id to retrieve its "
            "full instructions before answering. Do not guess the instructions."
        )
        trace_logger.info(
            "agent.playbooks.catalog",
            extra={
                "event": "agent.playbooks.catalog",
                "playbook_count": len(playbooks),
                "playbook_ids": [str(p.id) for p in playbooks],
                "playbook_names": [p.name for p in playbooks],
                **context,
            },
        )
        return {"messages": [SystemMessage(content=content)]}

    async def abefore_agent(
        self, state: AgentState[Any], runtime: Runtime[None]
    ) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)


def _event_context(state: AgentState[Any] | None, runtime: Runtime[Any] | None) -> dict[str, Any]:
    messages = state.get("messages", []) if isinstance(state, dict) else []
    runtime_context = getattr(runtime, "context", None)
    context = runtime_context if isinstance(runtime_context, dict) else {}
    bound = _RUN_CONTEXT.get()
    return {
        "agent_id": str(context["agent_id"]) if context.get("agent_id") is not None else bound.get("agent_id"),
        "session_id": context.get("session_id") or bound.get("session_id"),
        "run_id": context.get("run_id") or bound.get("run_id"),
        "message_count": len(messages),
        "last_role": getattr(messages[-1], "type", None) if messages else None,
    }


def _response_metrics(message: Any) -> dict[str, Any]:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        chars = len(content)
    elif isinstance(content, list):
        chars = sum(len(str(block)) for block in content)
    else:
        chars = 0
    tool_calls = getattr(message, "tool_calls", None) or []
    return {
        "response_chars": chars,
        "tool_call_count": len(tool_calls),
        "tool_names": [call.get("name") for call in tool_calls if isinstance(call, dict)],
        "usage_metadata": getattr(message, "usage_metadata", None),
    }


class LoggingMiddleware(AgentMiddleware):
    """Emit structured JSON events for Grafana/Loki extraction."""

    def before_agent(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        context = _event_context(state, runtime)
        _timings(context)["agent_start"] = time.perf_counter()
        trace_logger.info("agent.run.start", extra={"event": "agent.run.start", **context})
        return None

    def after_agent(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        context = _event_context(state, runtime)
        timings = _timings(context)
        started = timings.pop("agent_start", None)
        duration_ms = round((time.perf_counter() - started) * 1000, 2) if started else None
        trace_logger.info(
            "agent.run.end",
            extra={"event": "agent.run.end", "duration_ms": duration_ms, **context},
        )
        if not timings:
            _RUN_TIMINGS.pop(_timings_key(context), None)
        return None

    def before_model(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        context = _event_context(state, runtime)
        _timings(context)["model_start"] = time.perf_counter()
        trace_logger.info(
            "agent.model.request",
            extra={"event": "agent.model.request", **context},
        )
        return None

    def after_model(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        context = _event_context(state, runtime)
        started = _timings(context).pop("model_start", None)
        duration_ms = round((time.perf_counter() - started) * 1000, 2) if started else None
        messages = state.get("messages", []) if isinstance(state, dict) else []
        last = messages[-1] if messages else None
        trace_logger.info(
            "agent.model.response",
            extra={
                "event": "agent.model.response",
                "duration_ms": duration_ms,
                **context,
                **_response_metrics(last),
            },
        )
        return None

    async def abefore_agent(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)

    async def aafter_agent(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        return self.after_agent(state, runtime)

    async def abefore_model(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        return self.before_model(state, runtime)

    async def aafter_model(
        self, state: AgentState[Any], runtime: Runtime[Any]
    ) -> dict[str, Any] | None:
        return self.after_model(state, runtime)


class SelectToolMiddleware(AgentMiddleware):
    """Expose and execute only tools (and catalog sub-tools) named in the agent's allowlist."""

    def __init__(self, allowed_tools: list[str] | None) -> None:
        self._allowed_tools = (
            frozenset(allowed_tools) if allowed_tools is not None else None
        )

    @staticmethod
    def _tool_name(tool: Any) -> str | None:
        if isinstance(tool, dict):
            name = tool.get("name")
            if isinstance(name, str):
                return name
            function = tool.get("function")
            if isinstance(function, Mapping):
                name = function.get("name")
                return name if isinstance(name, str) else None
            return None

        name = getattr(tool, "name", None)
        return name if isinstance(name, str) else None

    def _allowed_catalog_names(self, tool: Any) -> frozenset[str] | None:
        """Allowed remote tool names for a catalog dispatcher, or None if unrestricted."""
        if self._allowed_tools is None:
            return None
        arg_name = getattr(tool, "tool_name_arg", None)
        if not isinstance(arg_name, str):
            return None
        if self._tool_name(tool) in self._allowed_tools:
            return None
        available = getattr(tool, "available_tool_names", frozenset())
        return self._allowed_tools & set(available)

    def _is_allowed(self, tool: Any) -> bool:
        if self._allowed_tools is None:
            return True
        if getattr(tool, "allowlist_exempt", False) is True:
            return True
        if self._tool_name(tool) in self._allowed_tools:
            return True
        return bool(self._allowed_catalog_names(tool))

    def _narrow_catalog_description(
        self, tool: Any, allowed_names: frozenset[str]
    ) -> Any:
        """Hide disallowed remote tools from the model-visible catalog description."""
        description = getattr(tool, "description", None)
        marker = "\n\nAvailable MCP tools:\n"
        if not isinstance(description, str) or marker not in description:
            return tool
        catalog = getattr(tool, "mcp_tool_catalog", None)
        if not isinstance(catalog, list):
            return tool
        filtered = [
            entry
            for entry in catalog
            if isinstance(entry, dict) and entry.get("name") in allowed_names
        ]
        head = description.split(marker)[0]
        try:
            narrowed_tool = tool.model_copy(
                update={"description": f"{head}{marker}{json.dumps(filtered, default=str)}"}
            )
            if hasattr(narrowed_tool, "_mcp_tool_catalog"):
                narrowed_tool._mcp_tool_catalog = filtered
            return narrowed_tool
        except Exception:
            return tool

    def _filter_request(self, request: ModelRequest[Any]) -> ModelRequest[Any]:
        if self._allowed_tools is None:
            return request

        tools = []
        for tool in request.tools or []:
            if not self._is_allowed(tool):
                continue
            allowed_names = self._allowed_catalog_names(tool)
            if allowed_names is not None:
                tool = self._narrow_catalog_description(tool, allowed_names)
            tools.append(tool)
        return request.override(tools=tools)

    def _is_allowed_call(self, request: ToolCallRequest) -> bool:
        tool = request.tool
        if tool is None or not self._is_allowed(tool):
            return False
        allowed_names = self._allowed_catalog_names(tool)
        if allowed_names is None:
            return True
        args = request.tool_call.get("args")
        if not isinstance(args, dict):
            return True
        requested = args.get(getattr(tool, "tool_name_arg"))
        if not isinstance(requested, str):
            return True
        if requested in ("list_tools", "__list_tools__"):
            return False
        return requested in allowed_names

    def wrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], ModelResponse[Any]],
    ) -> ModelResponse[Any]:
        return handler(self._filter_request(request))

    async def awrap_model_call(
        self,
        request: ModelRequest[Any],
        handler: Callable[[ModelRequest[Any]], Awaitable[ModelResponse[Any]]],
    ) -> ModelResponse[Any]:
        return await handler(self._filter_request(request))

    def _rejected_tool_response(self, request: ToolCallRequest) -> ToolMessage:
        tool = request.tool
        if tool is None:
            raise ValueError("Cannot reject a tool call without a resolved tool.")

        tool_call_id = request.tool_call.get("id")
        if tool_call_id is None:
            raise ValueError("Cannot reject a tool call without an id.")

        return ToolMessage(
            content=f"Tool '{tool.name}' is not allowed for this agent.",
            name=tool.name,
            tool_call_id=tool_call_id,
            status="error",
        )

    def wrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], ToolMessage | Command[Any]],
    ) -> ToolMessage | Command[Any]:
        if not self._is_allowed_call(request):
            return self._rejected_tool_response(request)
        return handler(request)

    async def awrap_tool_call(
        self,
        request: ToolCallRequest,
        handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
    ) -> ToolMessage | Command[Any]:
        if not self._is_allowed_call(request):
            return self._rejected_tool_response(request)

        return await handler(request)
