# Backend dev commands

Run all commands from `apps/backend`.

## Setup

```powershell
uv sync
Copy-Item .env.example .env  # then fill in values
```

## Run (dev)

```powershell
uv run fastapi dev src/backend/api/main.py
```

Or with uvicorn directly:

```powershell
uv run uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
```

The app loads `apps/backend/.env` automatically (see `backend.infra.config`).
You can also pass `--env-file .env` explicitly with `uv run`.

## Debug (VS Code)

Use the **"Backend: FastAPI (dev, debug)"** launch configuration from the workspace root.
It sets `cwd` to `apps/backend` and loads `apps/backend/.env`.

## Migrations

```powershell
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
uv run alembic downgrade -1
```
