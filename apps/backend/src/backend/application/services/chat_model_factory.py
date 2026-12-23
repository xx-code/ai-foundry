from langchain.chat_models import init_chat_model
from langchain_core.tools import BaseTool

from backend.application.services.ai_provider_key import AiProviderKeyService
from backend.application.services.ai_tool import AiToolService
from backend.application.services.dto.ai_tool import ToolSelectionDto
from backend.application.services.model import ModelService
from backend.application.services.dto.chat import ChatSetup
from backend.domain.enums.model_reasoning import ModelReasoning



class ChatModelFactory:

    def __init__(
        self,
        model_service: ModelService,
        ai_provider_key_service: AiProviderKeyService,
        ai_tool_service: AiToolService,
    ) -> None:
        self._model_service = model_service
        self._ai_provider_key_service = ai_provider_key_service
        self._ai_tool_service = ai_tool_service

    def create(self, model_id: str) -> ChatSetup:
        model = self._model_service.get_model(model_id).get_or_throw()
        key = self._ai_provider_key_service.get_api_key(model.provider_id).get_or_throw()
        reasoning = model.params.reasoning

        plain_model = init_chat_model(
            model=model.provider_model_id,
            api_key=key.api_key,
            temperature=model.params.temperature,
            timeout=model.params.timeout,
            max_tokens=model.params.max_tokens,
            reasoning_effort=None if reasoning == ModelReasoning.NONE else reasoning,
        )
        tools = self._load_tools(model)

        return ChatSetup(
            model=plain_model.bind_tools(tools) if tools else plain_model,
            plain_model=plain_model,
            tools={tool.name: tool for tool in tools},
            instruction=model.default_instruction,
        )

    def _load_tools(self, model) -> list[BaseTool]:
        if not model.tools:
            return []
        selections = [
            ToolSelectionDto(tool_type=t.tool_type, tool_id=t.tool_id)
            for t in model.tools
        ]
        return self._ai_tool_service.list_tools(selections).get_or_throw()