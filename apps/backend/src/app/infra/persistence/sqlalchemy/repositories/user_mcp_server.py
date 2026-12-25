from app.domain.entities.user_mcp_server import UserMcpServer
from app.infra.persistence.sqlalchemy.models.user_mcp_server import (
    UserMcpServerModel,
)
from app.infra.persistence.sqlalchemy.repositories.base import SqlAlchemyRepository


class SqlAlchemyUserMcpServerRepository(
    SqlAlchemyRepository[UserMcpServer, UserMcpServerModel]
):
    model = UserMcpServerModel
