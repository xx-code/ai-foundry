alembic revision --autogenerate -m "message of update db"
alembic upgrade head

uv run backend