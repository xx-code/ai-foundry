from collections.abc import Callable

from app.application.adapters.dto.tool import Tool
from app.application.adapters.ai_code_interpretor_tool import AiCodeInterpretorTool
from app.application.adapters.ai_web_tool import AiWebTool
from app.application.adapters.mcp_client_tool import McpClientTool
from app.application.services.dto.ai_tool import ToolSelectionDto
from app.application.services.dto.base import Result
from app.application.services.user_mcp_tool import UserMcpToolServerService
from app.domain.enums.ai_tool import AiToolType
from app.domain.exception import NotFoundException
from langchain_core.tools import BaseTool


class AiToolService:
    def __init__(
                self,
                ai_web_tools: AiWebTool,
                ai_code_interpretor_tools: AiCodeInterpretorTool,
                mcp_client_tools: McpClientTool,
                user_mcp_service: UserMcpToolServerService
            ) -> None:
        self._ai_web_tools = ai_web_tools
        self._ai_code_interpretor_tools = ai_code_interpretor_tools
        self._user_mcp_service = user_mcp_service
        self._mcp_client_tools = mcp_client_tools

    def _fetch_mcp_tool(self, id: str) -> Tool:
        user_mcp = self._user_mcp_service.get_user_mcp_server(
            id).get_or_throw()

        tool = self._mcp_client_tools.get_mcp_tool(user_mcp.app, user_mcp.cred)
        if tool is None:
            raise NotFoundException(
                "MCP_CLIENT_TOOL_NOT_FOUND", f"{user_mcp.app} not found")

        return tool

    def list_tools(self, selections: list[ToolSelectionDto]) -> Result[list[BaseTool]]:
        try:
            tool_factories: dict[
                AiToolType, tuple[Callable[[], BaseTool | None], ...]
            ] = {
                AiToolType.WEB_SEARCH: (
                    self._ai_web_tools.get_web_search_tool,
                    self._ai_web_tools.get_entities_tool,
                    self._ai_web_tools.get_knowledge_graph_tool,
                ),
                AiToolType.CODE_INTERPRETOR: (
                    self._ai_code_interpretor_tools.get_python_interpretor,
                    self._ai_code_interpretor_tools.get_python_interpretor_repl,
                    self._ai_code_interpretor_tools.get_js_interpretor,
                    self._ai_code_interpretor_tools.get_js_interpretor_repl,
                ),
            }

            tools: list[BaseTool] = []
            for selection in selections:
                if selection.tool_type == AiToolType.MCP_SERVER:
                    tool = self._fetch_mcp_tool(selection.tool_id)
                    tools.append(tool)
                    continue

                for create_tool in tool_factories[selection.tool_type]:
                    tool = create_tool()
                    if tool is not None:
                        tools.append(tool)

            return Result.success(tools)
        except Exception as e:
            return Result.fail(e)
