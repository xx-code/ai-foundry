from app.domain.entities.agent_tool import AgentTool
from app.infra.persistence.sqlalchemy.models.agent_tool import AgentToolModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyAgentToolRepository(SqlAlchemyRepository[AgentTool, AgentToolModel]):
    model = AgentToolModel
