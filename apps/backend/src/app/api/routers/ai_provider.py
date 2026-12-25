from fastapi import APIRouter, status

from app.api.dependencies import AiProviderKeyServiceDep, CryptoDep, CurrentUserIdDep
from app.api.schemas.ai_provider_key import (
    AddAiProviderKeyRequest,
    AiProviderKeyResponse,
    UpdateAiProviderKeyRequest,
)
from app.api.schemas.base import CreatedResponse, ListResponse
from app.application.services.dto.provider_key import AddProviderKeyDto


router = APIRouter(prefix="/ai-provider-keys", tags=["Ai Provider"])


def _mask_api_key(value: str, crypto) -> str:
    """Never expose stored ciphertext or the full secret to the client."""
    try:
        plain = crypto.decrypt(value)
    except Exception:
        return "••••••••"
    if len(plain) <= 8:
        return "••••••••"
    return f"{plain[:4]}••••{plain[-4:]}"


def _to_response(dto, crypto) -> AiProviderKeyResponse:
    return AiProviderKeyResponse(
        id=dto.provider_id,
        name=dto.name,
        provider=dto.provider,
        api_key=_mask_api_key(dto.api_key, crypto),
    )


@router.post("/add-key", response_model=CreatedResponse, status_code=status.HTTP_201_CREATED)
def add_key(
    request: AddAiProviderKeyRequest,
    user_id: CurrentUserIdDep,
    service: AiProviderKeyServiceDep,
) -> CreatedResponse:
    created = service.add_api_key(AddProviderKeyDto(
        user_id=user_id,
        provider=request.provider,
        name=request.name,
        api_key=request.api_key
    )).get_or_throw()

    return CreatedResponse(id=created.id)


@router.get("/{provider_id}", response_model=AiProviderKeyResponse)
def get_provider_key(
    provider_id: str,
    user_id: CurrentUserIdDep,
    service: AiProviderKeyServiceDep,
    crypto: CryptoDep,
) -> AiProviderKeyResponse:
    provider_key = service.get_api_key(provider_id=provider_id, user_id=user_id).get_or_throw()
    return _to_response(provider_key, crypto)


@router.put("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_provider_key(
    provider_id: str,
    request: UpdateAiProviderKeyRequest,
    user_id: CurrentUserIdDep,
    service: AiProviderKeyServiceDep,
) -> None:
    service.update_api_key(request.to_domain(provider_id, user_id)).get_or_throw()


@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_provider_key(
    provider_id: str,
    user_id: CurrentUserIdDep,
    service: AiProviderKeyServiceDep,
) -> None:
    service.delete_api_key(provider_id, user_id).get_or_throw()


@router.get("/", response_model=ListResponse[AiProviderKeyResponse])
def get_provider_keys(
    user_id: CurrentUserIdDep,
    service: AiProviderKeyServiceDep,
    crypto: CryptoDep,
) -> ListResponse[AiProviderKeyResponse]:
    provider_keys = service.get_api_keys(user_id).get_or_throw()

    return ListResponse(
        items=[_to_response(item, crypto) for item in provider_keys.items],
        total=provider_keys.total
    )
