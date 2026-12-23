from app.domain.entities.audit import Audit
from app.infra.persistence.sqlalchemy.models.audit import AuditModel
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyAuditRepository(SqlAlchemyRepository[Audit, AuditModel]):
    model = AuditModel
