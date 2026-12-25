from dataclasses import dataclass
from typing import Any
from langchain.chat_models import BaseChatModel
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool

from langchain.messages import HumanMessage, UsageMetadata


@dataclass
class AskModelDto:
    model_id: str
    message: HumanMessage
    session_id: str


@dataclass
class ChatModelDto:
    response: str | list[str | dict[Any, Any]]
    session_id: str
    usage_info: UsageMetadata | None
    tool_usage: dict[str, Any] | list[dict[str, Any]] | None = None


@dataclass(frozen=True)
class ChatSetup:
    """Everything needed to chat with one configured model."""

    model: Runnable          # with tools bound, if the model has any
    plain_model: BaseChatModel  # without tools, used for explanations
    tools: dict[str, BaseTool]
    instruction: str
