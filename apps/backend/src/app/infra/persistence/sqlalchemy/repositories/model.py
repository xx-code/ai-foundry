from uuid import UUID

from app.domain.queries.comparator import Comparator
from app.domain.queries.condition import Condition
from app.domain.queries.page import Page
from app.domain.queries.query import Query
from app.domain.entities.model import Model
from app.domain.repositories.model_repository import ModelRepository
from app.infra.persistence.sqlalchemy.models.model import ModelModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyModelRepository(SqlAlchemyRepository[Model, ModelModel], ModelRepository):
    model = ModelModel

    def get_by_user_id(self, user_id: UUID, query: Query | None = None) -> Page[Model]:
        query = Query(
            conditions=(
                Condition(field="user_id",
                          operator=Comparator.EQUAL, value=user_id),
            ),
        )
        return self.get_all(query)
