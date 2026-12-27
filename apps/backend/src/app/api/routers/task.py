from uuid import UUID

from fastapi import APIRouter
from starlette import status

from app.api.dependencies import CurrentUserIdDep, TaskServiceDep
from app.api.schemas.base import CreatedResponse, ListResponse
from app.api.schemas.task import CreateTaskRequest, TaskResponse, UpdateTaskRequest

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/", response_model=ListResponse[TaskResponse])
def list_tasks(
    user_id: CurrentUserIdDep,
    service: TaskServiceDep,
) -> ListResponse[TaskResponse]:
    tasks = service.list_tasks(UUID(user_id)).get_or_throw()
    return ListResponse(items=[TaskResponse.from_service(item) for item in tasks.items], total=tasks.total)


@router.post("/", response_model=CreatedResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    request: CreateTaskRequest,
    user_id: CurrentUserIdDep,
    service: TaskServiceDep,
) -> CreatedResponse:
    created = service.create_task(request.to_domain(UUID(user_id))).get_or_throw()
    return CreatedResponse.from_service(created)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: UUID,
    user_id: CurrentUserIdDep,
    service: TaskServiceDep,
) -> TaskResponse:
    task = service.get_task(task_id, UUID(user_id)).get_or_throw()
    return TaskResponse.from_service(task)


@router.put("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_task(
    task_id: UUID,
    request: UpdateTaskRequest,
    user_id: CurrentUserIdDep,
    service: TaskServiceDep,
) -> None:
    service.update_task(request.to_domain(task_id, UUID(user_id))).get_or_throw()


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: UUID,
    user_id: CurrentUserIdDep,
    service: TaskServiceDep,
) -> None:
    service.delete_task(task_id, UUID(user_id)).get_or_throw()
