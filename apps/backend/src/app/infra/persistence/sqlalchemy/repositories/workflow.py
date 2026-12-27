from app.domain.entities.workflow import Workflow
from app.infra.persistence.sqlalchemy.models.workflow import WorkflowModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyWorkflowRepository(SqlAlchemyRepository[Workflow, WorkflowModel]):
    model = WorkflowModel
