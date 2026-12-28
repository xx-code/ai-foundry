from typing import Protocol

from app.application.adapters.dto.tool import Tool

from app.application.adapters.dto.mcp_client_tool import McpServerInfoDto
from app.application.services.dto.user_mcp_tool import UserMcpServerCredDto
from app.domain.enums.mcp_client import McpClientApp


class McpClientTool(Protocol):

    def list_mcp_server_info(self) -> list[McpServerInfoDto]: ...

    def get_mcp_tool(self, mcp_tool_app: McpClientApp,
                     cred: UserMcpServerCredDto | None = None) -> Tool | None: ...
