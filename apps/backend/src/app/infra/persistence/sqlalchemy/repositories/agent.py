from app.domain.entities.agent import Agent
from app.infra.persistence.sqlalchemy.models.agent import AgentModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyAgentRepository(SqlAlchemyRepository[Agent, AgentModel]):
    model = AgentModel
