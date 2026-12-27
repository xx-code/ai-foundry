from app.domain.entities.trigger_run import TriggerRun
from app.infra.persistence.sqlalchemy.models.trigger_run import TriggerRunModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyTriggerRunRepository(SqlAlchemyRepository[TriggerRun, TriggerRunModel]):
    model = TriggerRunModel
