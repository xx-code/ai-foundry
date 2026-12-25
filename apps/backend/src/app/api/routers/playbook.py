from uuid import UUID

from fastapi import APIRouter
from starlette import status

from app.api.dependencies import CurrentUserIdDep, PlaybookServiceDep
from app.api.schemas.base import CreatedResponse, ListResponse
from app.api.schemas.playbook import (
    CreatePlaybookRequest,
    PlaybookResponse,
    UpdatePlaybookRequest,
)

router = APIRouter(prefix="/playbooks", tags=["playbooks"])


@router.get("/", response_model=ListResponse[PlaybookResponse])
def get_playbooks(
    user_id: CurrentUserIdDep,
    service: PlaybookServiceDep,
) -> ListResponse[PlaybookResponse]:
    playbooks = service.get_all_playbook(UUID(user_id)).get_or_throw()
    return ListResponse(
        items=[PlaybookResponse.from_service(item) for item in playbooks.items],
        total=playbooks.total,
    )


@router.post("/", response_model=CreatedResponse, status_code=status.HTTP_201_CREATED)
def create_playbook(
    request: CreatePlaybookRequest,
    user_id: CurrentUserIdDep,
    service: PlaybookServiceDep,
) -> CreatedResponse:
    created = service.create_playbook(request.to_domain(UUID(user_id))).get_or_throw()
    return CreatedResponse.from_service(created)


@router.get("/{playbook_id}", response_model=PlaybookResponse)
def get_playbook(
    playbook_id: UUID,
    user_id: CurrentUserIdDep,
    service: PlaybookServiceDep,
) -> PlaybookResponse:
    playbook = service.get_playbook(playbook_id, UUID(user_id)).get_or_throw()
    return PlaybookResponse.from_service(playbook)


@router.put("/{playbook_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_playbook(
    playbook_id: UUID,
    request: UpdatePlaybookRequest,
    user_id: CurrentUserIdDep,
    service: PlaybookServiceDep,
) -> None:
    service.update_playbook(request.to_domain(playbook_id, UUID(user_id))).get_or_throw()


@router.delete("/{playbook_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_playbook(
    playbook_id: UUID,
    user_id: CurrentUserIdDep,
    service: PlaybookServiceDep,
) -> None:
    service.delete_playbook(playbook_id, UUID(user_id)).get_or_throw()
