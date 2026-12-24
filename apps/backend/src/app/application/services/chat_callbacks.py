import logging
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler

logger = logging.getLogger(__name__)


class ChatLoggingCallback(BaseCallbackHandler):
    """Logs model and tool activity. LangChain calls these hooks automatically."""

    def __init__(self) -> None:
        self._tool_names: dict[UUID, str] = {}

    def on_tool_start(
        self, serialized: dict[str, Any], input_str: str, *, run_id: UUID, **kwargs: Any
    ) -> None:
        name = (serialized or {}).get("name", "unknown")
        self._tool_names[run_id] = name
        logger.info("tool.invoke.started tool_name=%s", name)

    def on_tool_end(self, output: Any, *, run_id: UUID, **kwargs: Any) -> None:
        name = self._tool_names.pop(run_id, "unknown")
        logger.info("tool.invoke.completed tool_name=%s", name)

    def on_tool_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        logger.warning(
            "tool.invoke.failed tool_name=%s error_type=%s error=%s",
            self._tool_names.pop(run_id, "unknown"),
            type(error).__name__,
            error,
        )

    def on_llm_error(self, error: BaseException, **kwargs: Any) -> None:
        logger.warning("model.invoke.failed error_type=%s error=%s",
                       type(error).__name__, error)
