# Backend dev commands

Run all commands from `apps/backend`.

## Structure

```
apps/backend/
├── alembic/              # migrations
├── alembic.ini
├── pyproject.toml        # uv project + installable `app` package
├── src/
│   └── app/              # import package: `from app...`
│       ├── main.py       # FastAPI entrypoint (`app.main:app`)
│       ├── api/          # routers, schemas, dependencies, error handlers
│       ├── application/  # use-case services, ports (adapters interfaces), DTOs
│       ├── domain/       # entities, value objects, enums, repository interfaces
│       └── infra/        # config, adapters, persistence, external tools
└── .env
```

`src/app` is an installed package, so the `.venv` interpreter resolves `app.*`
and third-party imports (langchain, fastapi, ...) everywhere: uv, Python, VS Code, Docker.

## Setup

```powershell
uv sync
Copy-Item .env.example .env  # then fill in values
```

## Run (dev)

```powershell
uv run backend                                  # console script (uvicorn --reload)
uv run uvicorn app.main:app --reload            # uvicorn directly
uv run python -m app.main                       # via Python module
.\.venv\Scripts\python.exe src\app\main.py      # via Python file (venv activated)
```

The app loads `apps/backend/.env` automatically (see `app.infra.config`).
You can also pass `--env-file .env` explicitly with `uv run`.

For production / Docker, use the same import string:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Debug (VS Code)

Select `apps/backend/.venv/Scripts/python.exe` as the workspace interpreter.
Workspace `.vscode/settings.json` points to it and adds `apps/backend/src` to
analysis paths so Pylance/Pyrefly resolve `app.*` and langchain imports.

Use the **"Backend: FastAPI (uvicorn)"** launch configuration from the workspace root.
It sets `cwd` to `apps/backend` and loads `apps/backend/.env`.

## Migrations

```powershell
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
uv run alembic downgrade -1
```
