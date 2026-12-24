from uuid import UUID

from app.domain.entities.user_password import UserPassword
from app.domain.repositories.user_password_repository import UserPasswordRepository
from app.infra.persistence.local_storage.repositories.base import LocalStorageRepository


# type: ignore
class LocalUserPasswordRepository(LocalStorageRepository[UserPassword], UserPasswordRepository):
    def get_by_user_id(self, id: UUID) -> UserPassword | None:
        for pwd in self._db.values():
            if pwd.user_id == id:
                return pwd
        return None
