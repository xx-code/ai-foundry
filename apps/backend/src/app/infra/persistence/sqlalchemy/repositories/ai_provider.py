from app.domain.entities.ai_provider_key import AiProviderKey
from app.infra.persistence.sqlalchemy.models.ai_provider_key import AiProviderKeyModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyAiProviderkeyRepository(SqlAlchemyRepository[AiProviderKey, AiProviderKeyModel]):
    model = AiProviderKeyModel
