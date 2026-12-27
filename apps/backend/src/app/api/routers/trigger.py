from uuid import UUID

from fastapi import APIRouter, Header
from starlette import status

from app.api.dependencies import CurrentUserIdDep, TriggerServiceDep
from app.api.schemas.base import CreatedResponse, ListResponse
from app.api.schemas.trigger import (
    CreateTriggerRequest,
    TriggerResponse,
    TriggerRunResponse,
    UpdateTriggerRequest,
)

router = APIRouter(prefix="/triggers", tags=["triggers"])


@router.get("/", response_model=ListResponse[TriggerResponse])
def list_triggers(
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
) -> ListResponse[TriggerResponse]:
    triggers = service.list_triggers(UUID(user_id)).get_or_throw()
    return ListResponse(
        items=[TriggerResponse.from_service(item) for item in triggers.items],
        total=triggers.total,
    )


@router.post("/", response_model=CreatedResponse, status_code=status.HTTP_201_CREATED)
def create_trigger(
    request: CreateTriggerRequest,
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
) -> CreatedResponse:
    created = service.create_trigger(request.to_domain(UUID(user_id))).get_or_throw()
    return CreatedResponse.from_service(created)


@router.get("/{trigger_id}", response_model=TriggerResponse)
def get_trigger(
    trigger_id: UUID,
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
) -> TriggerResponse:
    trigger = service.get_trigger(trigger_id, UUID(user_id)).get_or_throw()
    return TriggerResponse.from_service(trigger)


@router.put("/{trigger_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_trigger(
    trigger_id: UUID,
    request: UpdateTriggerRequest,
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
) -> None:
    service.update_trigger(request.to_domain(trigger_id, UUID(user_id))).get_or_throw()


@router.delete("/{trigger_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trigger(
    trigger_id: UUID,
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
) -> None:
    service.delete_trigger(trigger_id, UUID(user_id)).get_or_throw()


@router.post("/{trigger_id}/run", response_model=TriggerRunResponse)
def run_trigger(
    trigger_id: UUID,
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> TriggerRunResponse:
    run = service.dispatch_trigger(
        trigger_id,
        UUID(user_id),
        idempotency_key=idempotency_key,
        source_meta={"manual": True},
    ).get_or_throw()
    return TriggerRunResponse.from_service(run)


@router.get("/{trigger_id}/runs", response_model=ListResponse[TriggerRunResponse])
def list_trigger_runs(
    trigger_id: UUID,
    user_id: CurrentUserIdDep,
    service: TriggerServiceDep,
) -> ListResponse[TriggerRunResponse]:
    runs = service.list_runs(trigger_id, UUID(user_id)).get_or_throw()
    return ListResponse(
        items=[TriggerRunResponse.from_service(item) for item in runs.items],
        total=runs.total,
    )
