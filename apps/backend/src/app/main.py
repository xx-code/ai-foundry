from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.api.dependencies import get_database
from app.api.error_handlers import register_error_handlers
from app.api.routers import (
    ai_provider,
    auth,
    chat,
    health,
    model,
    playbook,
    user,
    user_mcp_server,
    agent,
    task,
    trigger,
)
from app.infra.logging import configure_logging


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging()
    yield
    get_database().dispose()  # closes the connection pool on shutdown


def create_app() -> FastAPI:
    app = FastAPI(title="AI Foundry", lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(ai_provider.router)
    app.include_router(user.router)
    app.include_router(model.router)
    app.include_router(chat.router)
    app.include_router(user_mcp_server.router)
    app.include_router(agent.router)
    app.include_router(playbook.router)
    app.include_router(task.router)
    app.include_router(trigger.router)
    return app


app = create_app()


def run() -> None:
    """Dev entrypoint: `uv run backend` (from apps/backend)."""
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    run()
