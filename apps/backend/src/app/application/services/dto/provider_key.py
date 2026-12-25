from __future__ import annotations
from dataclasses import dataclass

from app.domain.entities.ai_provider_key import AiProviderKey
from app.domain.enums.ai_provider import AiProvider


@dataclass
class AddProviderKeyDto:
    user_id: str
    provider: AiProvider
    name: str
    api_key: str


@dataclass
class UpdateProviderKeyDto:
    provider_id: str
    user_id: str
    name: str | None = None
    provider: AiProvider | None = None
    api_key: str | None = None


@dataclass
class AiProviderKeyDto:
    provider_id: str
    provider: AiProvider
    name: str
    api_key: str

    @classmethod
    def from_model(cls, model: AiProviderKey) -> AiProviderKeyDto:
        return AiProviderKeyDto(
            provider_id=str(model.id),
            provider=model.provider,
            name=model.name,
            api_key=model.api_key
        )
