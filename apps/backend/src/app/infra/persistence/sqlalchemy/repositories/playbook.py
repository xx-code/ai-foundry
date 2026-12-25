from app.domain.entities.playbook import Playbook
from app.infra.persistence.sqlalchemy.models.playbook import PlaybookModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyPlaybookRepository(SqlAlchemyRepository[Playbook, PlaybookModel]):
    model = PlaybookModel
