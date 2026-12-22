from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from .dependencies import get_database
from .error_handlers import register_error_handlers
from .routers import auth, ai_provider, user, model, chat, user_mcp_server


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    yield
    get_database().dispose()  # closes the connection pool on shutdown


def create_app() -> FastAPI:
    app = FastAPI(title="AI Foundry", lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(auth.router)
    app.include_router(ai_provider.router)
    app.include_router(user.router)
    app.include_router(model.router)
    app.include_router(chat.router)
    app.include_router(user_mcp_server.router)

    return app


app = create_app()


def run() -> None:
    """Dev entrypoint: `uv run backend` (from apps/backend)."""
    import uvicorn

    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )