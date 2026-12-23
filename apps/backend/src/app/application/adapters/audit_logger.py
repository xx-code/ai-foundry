from typing import Protocol
from app.domain.entities.audit import Audit


class AuditLogger(Protocol):
    def log(self, audit: Audit): ...
