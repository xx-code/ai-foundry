from typing import Protocol
from uuid import UUID

from app.domain.queries.page import Page
from app.domain.queries.query import Query
from app.domain.entities.model import Model
from app.domain.repositories.repository import Repository


class ModelRepository(Repository[Model], Protocol):
    def get_by_user_id(self, user_id: UUID, query: Query |
                       None = None) -> Page[Model]: ...
