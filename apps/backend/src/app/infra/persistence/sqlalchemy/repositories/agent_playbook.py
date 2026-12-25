from app.domain.entities.agent_playbook import AgenPlaybook
from app.infra.persistence.sqlalchemy.models.agent_playbook import AgentPlaybookModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyAgentPlaybookRepository(
    SqlAlchemyRepository[AgenPlaybook, AgentPlaybookModel]
):
    model = AgentPlaybookModel
