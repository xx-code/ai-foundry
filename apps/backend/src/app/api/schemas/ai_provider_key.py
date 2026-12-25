from __future__ import annotations
from pydantic import BaseModel

from app.application.services.dto.provider_key import AiProviderKeyDto, UpdateProviderKeyDto
from app.domain.enums.ai_provider import AiProvider


class AddAiProviderKeyRequest(BaseModel):
    name: str
    api_key: str
    provider: AiProvider


class UpdateAiProviderKeyRequest(BaseModel):
    name: str | None = None
    api_key: str | None = None
    provider: AiProvider | None = None

    def to_domain(self, provider_id: str, user_id: str) -> UpdateProviderKeyDto:
        return UpdateProviderKeyDto(
            provider_id=provider_id,
            user_id=user_id,
            name=self.name,
            provider=self.provider,
            api_key=self.api_key,
        )


class AiProviderKeyResponse(BaseModel):
    id: str
    name: str
    provider: AiProvider
    api_key: str

    @classmethod
    def from_service(cls, dto: AiProviderKeyDto) -> AiProviderKeyResponse:
        return AiProviderKeyResponse(
            id=dto.provider_id,
            name=dto.name,
            api_key=dto.api_key,
            provider=dto.provider
        )
