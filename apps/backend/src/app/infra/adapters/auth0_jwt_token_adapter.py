import logging
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import jwt
from jwt import PyJWKClient

from app.domain.exception import UnAuthorizedException

logger = logging.getLogger("app.infra.auth.logging")


class Auth0JwtTokenService:
    def __init__(self, authority: str, audience: str) -> None:
        if not authority:
            raise ValueError("AUTH_AUTHORITY is required when IS_LOCAL_AUTH is false")
        audiences = tuple(item.strip() for item in audience.split(",") if item.strip())
        if not audiences:
            raise ValueError("AUTH_AUDIENCE is required when IS_LOCAL_AUTH is false")

        normalized = authority.strip().rstrip("/")
        if not normalized.startswith(("http://", "https://")):
            normalized = f"https://{normalized}"

        parts = urlsplit(normalized)
        host = (parts.hostname or "").lower()
        is_local = host in {"localhost", "127.0.0.1", "::1"}
        if parts.scheme == "http" and not is_local:
            # Auth0 endpoints reject plain HTTP (426 Upgrade Required).
            parts = parts._replace(scheme="https")
            normalized = urlunsplit(parts).rstrip("/")
        self._issuer = normalized + "/"
        self._audiences = audiences
        self._jwks_client = PyJWKClient(f"{normalized}/.well-known/jwks.json")

    def create_access_token(self, subject: str) -> str:
        """Auth0 tokens are issued by Auth0 (frontend flow)."""
        raise NotImplementedError("Auth0 access tokens are issued by Auth0")

    def verify_claims(self, token: str) -> dict[str, Any]:
        try:
            signing_key = self._jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self._audiences,
                issuer=self._issuer,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as e:
            logger.error(e)
            raise UnAuthorizedException("INVALID_TOKEN", "Token invalide ou expiré") from e
        return payload

    def verify(self, token: str) -> str:
        return str(self.verify_claims(token)["sub"])
