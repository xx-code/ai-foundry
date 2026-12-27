from app.domain.entities.trigger import Trigger
from app.infra.persistence.sqlalchemy.models.trigger import TriggerModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyTriggerRepository(SqlAlchemyRepository[Trigger, TriggerModel]):
    model = TriggerModel
