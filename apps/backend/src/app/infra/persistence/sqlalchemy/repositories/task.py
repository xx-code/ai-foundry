from app.domain.entities.task import Task
from app.infra.persistence.sqlalchemy.models.task import TaskModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyTaskRepository(SqlAlchemyRepository[Task, TaskModel]):
    model = TaskModel
