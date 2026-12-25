from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.domain.exception import UnAuthorizedException  # adapte le chemin


class JwtTokenService:
    def __init__(self, secret: str, algorithm: str = "HS256", expires_minutes: int = 60) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self._expires = timedelta(minutes=expires_minutes)

    def create_access_token(self, subject: str) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub": subject,
            "iat": now,
            "exp": now + self._expires,  # type: ignore
        }
        # type: ignore
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def verify_claims(self, token: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(  # type: ignore
                token,
                self._secret,
                algorithms=[self._algorithm],  #
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as e:
            raise UnAuthorizedException(
                "INVALID_TOKEN", "Token invalide ou expiré") from e
        return payload

    def verify(self, token: str) -> str:
        return str(self.verify_claims(token)["sub"])
