import json

from langchain.messages import ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool


def run_tool(
    tool: BaseTool | None, call: dict, config: RunnableConfig
) -> tuple[ToolMessage, str]:
    """Run one tool call. Errors are returned to the model, not raised."""
    name = call["name"]
    status = "error"

    if tool is None:
        content = json.dumps({"error": f"Unknown tool: {name}"})
    else:
        try:
            result = tool.invoke(call.get("args") or {}, config=config)
            content = result if isinstance(
                result, str) else json.dumps(result, default=str)
            status = "completed"
        except Exception as exc:  # logged by ChatLoggingCallback.on_tool_error
            content = json.dumps({
                "error": str(exc),
                "error_type": type(exc).__name__,
                "tool_name": name,
                "hint": "Check required fields and non-null types (e.g., booleans) in args before retrying.",
            })

    return ToolMessage(content=content, tool_call_id=call["id"]), status
