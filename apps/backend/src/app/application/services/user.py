import uuid
from typing import Any

from app.application.adapters.audit_logger import AuditLogger
from app.domain.entities.audit import Audit
from app.domain.enums.audit import AuditAction

from ...domain.entities.user import User
from ...domain.entities.user_password import UserPassword
from ...domain.repositories.user_password_repository import UserPasswordRepository
from ...domain.repositories.user_repository import UserRepository
from ...domain.repositories.unit_of_work import UnitOfWork
from ...domain.exception import AlreadyExistException, ValidationException, NotFoundException, UnAuthorizedException
from ..adapters.password_hasher import PasswordHasher
from .dto.base import CreatedDto
from .dto.user import UserRegisterDto, GetUserDto
from .dto.base import Result


class UserService:

    def __init__(
            self,
            user_repo: UserRepository,
            user_pwd_repo: UserPasswordRepository,
            hash_crypto: PasswordHasher,
            audit_logger: AuditLogger,
            uow: UnitOfWork) -> None:
        self._user_repo = user_repo
        self._user_pwd_repo = user_pwd_repo
        self._hash_crypto = hash_crypto
        self._audit_logger = audit_logger
        self._uow = uow

    def verify_password_valid(self, pwd: str):
        """
            Verify if the password is valid min 6 characteres with special case
            if not Raise ValidationException("PASSWORD_INVALID", "le mot de pass est invalid")
        """
        if len(pwd) < 6:
            raise ValidationException(
                "PASSWORD_INVALID",
                "Le mot de passe doit contenir au moins 6 caractères"
            )

        if not any(c.isupper() for c in pwd):
            raise ValidationException(
                "PASSWORD_INVALID",
                "Le mot de passe doit contenir au moins une majuscule"
            )

        if not any(not c.isalnum() for c in pwd):
            raise ValidationException(
                "PASSWORD_INVALID",
                "Le mot de passe doit contenir au moins un caractère spécial"
            )

    def register_new_user(self, new_user: UserRegisterDto) -> Result[CreatedDto]:
        try:
            if self._user_repo.get_by_email_or_user_name(new_user.user_name) is not None:
                raise AlreadyExistException(
                    "USER_ALREADY_EXIST", "l'utilisateur existe deja")

            if self._user_repo.get_by_email_or_user_name(new_user.email) is not None:
                raise AlreadyExistException(
                    "USER_ALREADY_EXIST", "l'emeail existe deja")

            self.verify_password_valid(new_user.password)
            pwd_hash = self._hash_crypto.crypt(new_user.password)

            created_user = User(
                email=new_user.email, user_name=new_user.user_name, external_id=new_user.external_id)

            self._user_repo.create(created_user)
            created_user_password = UserPassword(
                user_id=created_user.id, hashed_pwd=pwd_hash)
            self._user_pwd_repo.create(created_user_password)

            self._audit_logger.log(Audit(
                action=AuditAction.CREATE,
                entity_type="User",
                entity_id=str(created_user.id),
            ))

            self._uow.commit()

            return Result.success(CreatedDto(id=str(created_user.id)))
        except Exception as e:
            self._uow.rollback()
            return Result.fail(e)

    def login_user(self, email_or_user_name: str, password: str) -> Result[GetUserDto]:
        try:
            user = self._user_repo.get_by_email_or_user_name(
                email_or_user_name)
            if user is None:
                raise UnAuthorizedException(
                    "UNAUTHORIZE_USER", "Mauvais credential")

            user_password = self._user_pwd_repo.get_by_user_id(user.id)
            if user_password is None:
                raise UnAuthorizedException(
                    "UNAUTHORIZE_USER", "Mauvais credential")

            if self._hash_crypto.verify(pwd=password, hashed=user_password.hashed_pwd) is False:
                raise UnAuthorizedException(
                    "UNAUTHORIZE_USER", "Mauvais credential")

            self._audit_logger.log(Audit(
                action=AuditAction.LOGIN,
                entity_type="User",
                actor_id=user.id,
                entity_id=str(user.id)
            ))

            self._uow.commit()

            return Result.success(GetUserDto(id=str(user.id), email=user.email, user_name=user.user_name))
        except Exception as e:
            self._audit_logger.log(Audit(
                action=AuditAction.LOGIN,
                entity_type="User",
                entity_id="",
                is_fail=True,
                changes={
                    "email_or_username": email_or_user_name,
                    "password": password
                }
            ))
            return Result.fail(e)

    @staticmethod
    def _claim_as_str(claims: dict[str, Any], key: str) -> str | None:
        value = claims.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None

    @classmethod
    def _first_claim(cls, claims: dict[str, Any], *keys: str) -> str | None:
        for key in keys:
            value = cls._claim_as_str(claims, key)
            if value:
                return value
        return None

    @staticmethod
    def _synthetic_email(external_id: str) -> str:
        safe = "".join(ch if ch.isalnum() else "-" for ch in external_id).strip("-").lower()
        safe = safe[:60] or "user"
        return f"{safe}@external.local"

    def _ensure_unique_username(self, base: str) -> str:
        candidate = base.strip() or "user"
        candidate = candidate[:30]
        if self._user_repo.get_by_email_or_user_name(candidate) is None:
            return candidate
        suffix = uuid.uuid4().hex[:6]
        trimmed = candidate[: max(1, 30 - len(suffix) - 1)]
        return f"{trimmed}-{suffix}"

    def _ensure_unique_email(self, email: str, external_id: str) -> str:
        if self._user_repo.get_by_email_or_user_name(email) is None:
            return email
        return self._synthetic_email(f"{external_id}-{uuid.uuid4().hex[:6]}")

    def get_or_create_from_auth0_claims(self, claims: dict[str, Any]) -> Result[GetUserDto]:
        try:
            external_id = self._first_claim(claims, "sub")
            if not external_id:
                raise UnAuthorizedException("INVALID_TOKEN", "Token invalide ou expiré")

            existing = self._user_repo.get_by_external_id(external_id)
            if existing is not None:
                return Result.success(
                    GetUserDto(id=str(existing.id), email=existing.email, user_name=existing.user_name)
                )

            username = self._first_claim(
                claims,
                "preferred_username",
                "username",
                "nickname",
                "name",
                "agni-api/name",
                "ai-foundry-api/name",
            ) or "user"
            email = self._first_claim(
                claims,
                "ai-foundry-api/email", "agni-api/email", "email") or self._synthetic_email(external_id)

            username = self._ensure_unique_username(username)
            email = self._ensure_unique_email(email, external_id)

            new_user = User(
                email=email,
                user_name=username,
                external_id=external_id,
            )
            self._user_repo.create(new_user)

            self._audit_logger.log(Audit(
                action=AuditAction.CREATE,
                entity_type="User",
                entity_id=str(new_user.id),
                changes={"source": "auth0", "external_id": external_id},
            ))

            self._uow.commit()

            return Result.success(
                GetUserDto(id=str(new_user.id), email=new_user.email, user_name=new_user.user_name)
            )
        except Exception as e:
            self._uow.rollback()
            return Result.fail(e)

    def fetch_user(self, id: str) -> Result[GetUserDto]:
        try:
            user = self._user_repo.get(uuid.UUID(id))
            if user is None:
                raise NotFoundException(
                    "USER_NOT_FOUND", "l'utilisateur est introuvable")

            user_dto = GetUserDto(
                id=str(user.id), email=user.email, user_name=user.user_name)

            return Result.success(user_dto)
        except Exception as e:
            return Result.fail(e)
