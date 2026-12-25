from app.application.adapters.audit_logger import AuditLogger
from app.domain.entities.audit import Audit
from app.domain.repositories.repository import Repository


class AuditLoggerAdapter(AuditLogger):
    def __init__(self, audit_repository: Repository[Audit]) -> None:
        self._audit_repo = audit_repository

    def log(self, audit: Audit):
        self._audit_repo.create(audit)
