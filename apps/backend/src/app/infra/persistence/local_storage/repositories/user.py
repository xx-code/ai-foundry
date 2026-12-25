from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.infra.persistence.local_storage.repositories.base import LocalStorageRepository


# type: ignore
class LocalUserRepository(LocalStorageRepository[User], UserRepository):
    def get_by_email_or_user_name(self, email_or_username: str) -> User | None:
        for user in self._db.values():
            if email_or_username in (user.email, user.user_name):
                return user
        return None

    def get_by_external_id(self, external_id: str) -> User | None:
        for user in self._db.values():
            if user.external_id == external_id:
                return user
        return None
