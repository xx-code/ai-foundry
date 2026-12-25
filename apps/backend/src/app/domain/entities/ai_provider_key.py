from datetime import datetime
from uuid import UUID

from app.domain.entities.entity import Entity
from app.domain.enums.ai_provider import AiProvider


class AiProviderKey(Entity):

    def __init__(
            self,
            user_id: UUID,
            provider: AiProvider,
            api_key: str,
            name: str,
            id: UUID | None = None,
            created_at: datetime | None = None,
            updated_at: datetime | None = None):
        super().__init__(id, created_at, updated_at)
        self._provider = provider
        self._api_key = api_key
        self._name = name
        self._user_id = user_id

    @property
    def user_id(self) -> UUID:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    def set_name(self, name: str):
        if self._name != name:
            self._name = name
            self._mark_changed()

    @property
    def provider(self) -> AiProvider:
        return self._provider

    def set_provider(self, provider: AiProvider):
        if self._provider != provider:
            self._provider = provider
            self._mark_changed()

    @property
    def api_key(self) -> str:
        return self._api_key

    def set_api_key(self, api_key: str):
        if self._api_key != api_key:
            self._api_key = api_key
            self._mark_changed()
