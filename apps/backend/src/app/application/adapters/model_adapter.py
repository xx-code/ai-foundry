from typing import Protocol

from app.application.adapters.dto.model_adapter import (
    ListAiProviderModelDto,
    AiProviderModelDto,
)
from app.application.services.dto.base import ListDto


class ProviderAiModelRepository(Protocol):

    def list_model(
        self, input: ListAiProviderModelDto) -> ListDto[AiProviderModelDto]: ...

    def exist_model(self, input: ListAiProviderModelDto,
                    model_id: str) -> bool: ...
