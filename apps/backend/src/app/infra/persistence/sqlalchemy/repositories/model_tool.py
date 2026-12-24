from app.domain.entities.model_tool import ModelTool
from app.infra.persistence.sqlalchemy.models.model_tool import ModelToolModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyModelToolRepository(
    SqlAlchemyRepository[ModelTool, ModelToolModel]
):
    model = ModelToolModel
