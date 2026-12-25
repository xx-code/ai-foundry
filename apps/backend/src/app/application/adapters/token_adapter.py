from typing import Any, Protocol


class TokenAdapter(Protocol):
    def create_access_token(self, subject: str) -> str: ...

    def verify(self, token: str) -> str:
        """Return `sub` du token, or raise UnAuthorizedException."""
        ...

    def verify_claims(self, token: str) -> dict[str, Any]:
        """Return token claims , or rise UnAuthorizedException."""
        ...
