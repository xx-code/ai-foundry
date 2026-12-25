# AI Foundry

A lightweight platform for deploying AI models and building agents on top of them. It provides a web UI and API to manage provider keys, models, agents, playbooks, MCP servers, and chat sessions.

## Features

- **Model management** — connect AI provider keys and deploy/configure models
- **Agents** — create and manage agents backed by your deployed models
- **Playbooks** — define reusable playbooks for agent workflows
- **MCP servers** — register and manage user MCP server connections
- **Playground / chat** — test models and agents through a chat interface
- **Authentication** — local JWT auth or Auth0 (configurable)

## Tech stack

- **Backend:** FastAPI, SQLAlchemy, Alembic, PostgreSQL (Python 3.12+)
- **Frontend:** Nuxt 4, Vue 3, Nuxt UI, Tailwind CSS
- **Package managers:** [uv](https://docs.astral.sh/uv/) (backend), Yarn (frontend)

## Project structure

```text
.
├── apps/
│   ├── backend/      # FastAPI API (app.main:app)
│   └── frontend/     # Nuxt web app
├── config/           # Dockerfiles (api, frontend)
└── .github/workflows # CI/CD workflows
```

## Getting started

### Prerequisites

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Node.js and Yarn
- A PostgreSQL database

### 1. Backend

```bash
cd apps/backend
cp .env.example .env   # update values for your environment
uv sync
uv run alembic upgrade head
uv run backend
```

The API starts at `http://localhost:8000` (dev entrypoint with auto-reload).

### 2. Frontend

```bash
cd apps/frontend
cp .env.example .env   # update values for your environment
yarn install
yarn dev
```

The web app starts on the Nuxt dev server (default `http://localhost:3000`).

## Environment variables

See the example files for the full list:

- [`apps/backend/.env.example`](apps/backend/.env.example) — database URL, auth mode (`IS_LOCAL_AUTH`), JWT/crypto secrets, Auth0 settings, MCP settings
- [`apps/frontend/.env.example`](apps/frontend/.env.example) — API base URL and Auth0/public auth settings

## Database migrations

When changing backend models, create and apply a migration:

```bash
cd apps/backend
uv run alembic revision --autogenerate -m "describe your change"
uv run alembic upgrade head
```

## Docker

Dockerfiles are provided in `config/`:

- `config/api/dockerfile` — builds and runs the FastAPI backend
- `config/frontend/dockerfile` — builds and serves the Nuxt frontend

Build them from the repository root so the `apps/` paths resolve correctly, for example:

```bash
docker build -f config/api/dockerfile -t ai-foundry-api .
docker build -f config/frontend/dockerfile -t ai-foundry-web .
```

## License

[MIT](LICENSE)
