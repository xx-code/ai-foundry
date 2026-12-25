
import uuid

from app.application.adapters.crypto import Crypto
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.application.services.dto.base import CreatedDto, ListDto, Result
from app.application.services.dto.provider_key import AddProviderKeyDto, AiProviderKeyDto, UpdateProviderKeyDto
from app.domain.entities.ai_provider_key import AiProviderKey
from app.domain.exception import AlreadyExistException, ForbiddenException, NotFoundException
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork
from app.domain.repositories.user_repository import UserRepository


class AiProviderKeyService:

    def __init__(
                self,
                ai_provider_key_repo: Repository[AiProviderKey],
                crypto: Crypto,
                user_repo: UserRepository,
                uow: UnitOfWork
            ) -> None:
        self._user_repo = user_repo
        self._crypto = crypto
        self._ai_provider_key_repo = ai_provider_key_repo
        self._uow = uow

    def add_api_key(self, input: AddProviderKeyDto) -> Result[CreatedDto]:
        try:
            user = self._user_repo.get(uuid.UUID(input.user_id))
            if user is None:
                raise NotFoundException(
                    "USER_NOT_FOUND", "l'utilisateur est introuvable")

            encrypt_value = self._crypto.encrypt(input.api_key)

            if self._ai_provider_key_repo.exists(Query(
                conditions=(
                    Condition("user_id", Comparator.EQUAL, user.id),
                    Condition("name", Comparator.EQUAL, input.name),
                )
            )):
                raise AlreadyExistException(
                    "KEY_PROVIDER_NAME_ALREADY_EXIST", f"name for key provider already exist {input.name} ")

            new_ai_provider_key = AiProviderKey(
                user_id=user.id,
                provider=input.provider,
                api_key=encrypt_value,
                name=input.name
            )

            self._ai_provider_key_repo.create(new_ai_provider_key)

            self._uow.commit()

            return Result.success(CreatedDto(str(new_ai_provider_key.id)))
        except Exception as e:
            return Result.fail(e)

    def _get_owned_provider_key(self, provider_id: str, user_id: str) -> AiProviderKey:
        provider_key = self._ai_provider_key_repo.get(uuid.UUID(provider_id))
        if provider_key is None:
            raise NotFoundException(
                "AI_PROVIDER_ID_NOT_FOUND", "Ai provideur key est introuvable")
        if provider_key.user_id != uuid.UUID(user_id):
            raise ForbiddenException("AI_PROVIDER_KEY_USER_FORBIDDEN")
        return provider_key

    def get_api_key(self, provider_id: str, user_id: str | None = None) -> Result[AiProviderKeyDto]:
        try:
            provider_key = self._ai_provider_key_repo.get(
                uuid.UUID(provider_id))
            if provider_key is None:
                raise NotFoundException(
                    "AI_PROVIDER_ID_NOT_FOUND", "Ai provideur key est introuvable")
            if user_id is not None and provider_key.user_id != uuid.UUID(user_id):
                raise ForbiddenException("AI_PROVIDER_KEY_USER_FORBIDDEN")

            api_key = self._crypto.decrypt(provider_key.api_key)

            return Result.success(AiProviderKeyDto(
                provider_id=provider_id,
                provider=provider_key.provider,
                api_key=api_key,
                name=provider_key.name
            ))
        except Exception as e:
            return Result.fail(e)

    def update_api_key(self, input: UpdateProviderKeyDto) -> Result[None]:
        try:
            provider_key = self._get_owned_provider_key(input.provider_id, input.user_id)

            if input.name is not None:
                if self._ai_provider_key_repo.exists(Query(
                    conditions=(
                        Condition("user_id", Comparator.EQUAL, provider_key.user_id),
                        Condition("name", Comparator.EQUAL, input.name),
                        Condition("id", Comparator.NOT_EQUAL, provider_key.id),
                    )
                )):
                    raise AlreadyExistException(
                        "KEY_PROVIDER_NAME_ALREADY_EXIST", f"name for key provider already exist {input.name}")
                provider_key.set_name(input.name)

            if input.provider is not None:
                provider_key.set_provider(input.provider)

            if input.api_key is not None:
                provider_key.set_api_key(self._crypto.encrypt(input.api_key))

            if provider_key.has_changed:
                self._ai_provider_key_repo.update(provider_key)
                self._uow.commit()

            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def delete_api_key(self, provider_id: str, user_id: str) -> Result[None]:
        try:
            provider_key = self._get_owned_provider_key(provider_id, user_id)
            self._ai_provider_key_repo.delete(str(provider_key.id))
            self._uow.commit()
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def get_api_keys(self, user_id) -> Result[ListDto[AiProviderKeyDto]]:
        try:
            user = self._user_repo.get(uuid.UUID(user_id))
            if user is None:
                raise NotFoundException(
                    "USER_NOT_FOUND", "l'utilisateur est introuvable")

            providerKeys = self._ai_provider_key_repo.get_all(Query(
                conditions=(Condition("user_id", Comparator.EQUAL, user.id),)
            ))

            items = []
            for item in providerKeys.items:
                items.append(AiProviderKeyDto.from_model(item))

            return Result.success(ListDto(
                items=items,
                total=providerKeys.total
            ))
        except Exception as e:
            return Result.fail(e)
