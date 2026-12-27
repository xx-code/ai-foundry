from uuid import UUID

from jsonschema import Draft202012Validator, ValidationError as JsonSchemaValidationError

from app.application.services.dto.base import CreatedDto, ListDto, Result
from app.application.services.dto.task import CreateTaskDto, TaskDto, UpdateTaskDto, unwrap_output_schema
from app.domain.entities.agent import Agent
from app.domain.entities.task import Task
from app.domain.exception import ForbiddenException, NotFoundException, ValidationException
from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.query import Query
from app.domain.repositories.repository import Repository
from app.domain.repositories.unit_of_work import UnitOfWork
from app.domain.repositories.user_repository import UserRepository


class TaskService:
    def __init__(
            self,
            user_repo: UserRepository,
            agent_repo: Repository[Agent],
            task_repo: Repository[Task],
            uow: UnitOfWork,
    ) -> None:
        self._user_repo = user_repo
        self._agent_repo = agent_repo
        self._task_repo = task_repo
        self._uow = uow

    def _get_owned_task(self, task_id: UUID, user_id: UUID) -> Task:
        task = self._task_repo.get(task_id)
        if task is None:
            raise NotFoundException("TASK_NOT_FOUND", "La task est introuvable")
        if task.user_id != user_id:
            raise ForbiddenException("TASK_USER_FORBIDDEN")
        return task

    def _ensure_agent_owned(self, agent_id: UUID, user_id: UUID) -> None:
        agent = self._agent_repo.get(agent_id)
        if agent is None:
            raise NotFoundException("AGENT_NOT_FOUND", "L'agent est introuvable")
        if agent.user_id != user_id:
            raise ForbiddenException("AGENT_USER_FORBIDDEN")

    @staticmethod
    def _validate_output_schema(output_schema: dict) -> None:
        schema = unwrap_output_schema(output_schema)
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValidationException(
                "TASK_OUTPUT_SCHEMA_INVALID",
                "output_schema doit etre un JSON Schema de type object"
            )
        try:
            Draft202012Validator.check_schema(schema)
        except JsonSchemaValidationError as e:
            raise ValidationException("TASK_OUTPUT_SCHEMA_INVALID", f"output_schema invalide: {e.message}") from e

    def create_task(self, data: CreateTaskDto) -> Result[CreatedDto]:
        try:
            user = self._user_repo.get(data.user_id)
            if user is None:
                raise NotFoundException("USER_NOT_FOUND", "l'utilisateur est introuvable")
            self._ensure_agent_owned(data.agent_id, data.user_id)
            self._validate_output_schema(data.output_schema)

            task = Task(
                user_id=data.user_id,
                name=data.name,
                agent_id=data.agent_id,
                input=data.input,
                output_schema=data.output_schema,
            )
            self._task_repo.create(task)
            self._uow.commit()
            return Result.success(CreatedDto(str(task.id)))
        except Exception as e:
            return Result.fail(e)

    def update_task(self, data: UpdateTaskDto) -> Result[None]:
        try:
            task = self._get_owned_task(data.task_id, data.user_id)

            if data.name is not None:
                task.set_name(data.name)
            if data.agent_id is not None:
                self._ensure_agent_owned(data.agent_id, data.user_id)
                task.set_agent_id(data.agent_id)
            if data.input is not None:
                task.set_input(data.input)
            if data.output_schema is not None:
                self._validate_output_schema(data.output_schema)
                task.set_output_schema(data.output_schema)

            if task.has_changed:
                self._task_repo.update(task)
                self._uow.commit()
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)

    def get_task(self, task_id: UUID, user_id: UUID) -> Result[TaskDto]:
        try:
            task = self._get_owned_task(task_id, user_id)
            return Result.success(TaskDto.from_model(task))
        except Exception as e:
            return Result.fail(e)

    def list_tasks(self, user_id: UUID) -> Result[ListDto[TaskDto]]:
        try:
            user = self._user_repo.get(user_id)
            if user is None:
                raise NotFoundException("USER_NOT_FOUND", "l'utilisateur est introuvable")

            query = Query(
                conditions=(Condition(field="user_id", operator=Comparator.EQUAL, value=user_id),)
            )
            tasks = self._task_repo.get_all(query)
            return Result.success(ListDto(items=[TaskDto.from_model(t) for t in tasks.items], total=tasks.total))
        except Exception as e:
            return Result.fail(e)

    def delete_task(self, task_id: UUID, user_id: UUID) -> Result[None]:
        try:
            task = self._get_owned_task(task_id, user_id)
            self._task_repo.delete(str(task.id))
            self._uow.commit()
            return Result.success(None)
        except Exception as e:
            return Result.fail(e)
