import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the backend project root (apps/backend/.env) when present.
_BACKEND_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(_BACKEND_ROOT / ".env")


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "")
    jwt_secret: str = os.getenv("JWT_SECRET", "")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = max(60, int(os.getenv("JWT_EXPIRE_MINUTES", "120")))
    crypt_secret: str = os.getenv("CRYPTO_SECRET", "")
    diff_bot_api_token: str = os.getenv("DIFF_BOT_API_TOKEN", "")
    agni_mcp_url: str = os.getenv("AGNI_MCP_URL", "")
    agni_mcp_auth_endpoint_url: str = os.getenv("AGNI_MCP_AUTH_ENDPOINT", "")
    is_local_auth: bool = _env_bool("IS_LOCAL_AUTH", False)
    auth_authority: str = os.getenv("AUTH_AUTHORITY", "")
    auth_audience: str = os.getenv("AUTH_AUDIENCE", "")


def get_settings() -> Settings:
    return Settings()
