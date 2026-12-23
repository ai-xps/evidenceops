# Setup

Python 3.12 and `uv` are required.

```bash
uv python install 3.12
uv sync --extra dev
cp .env.example .env
uv run pytest -q
uv run python scripts/demo.py
```

Optional Compose slice:

```bash
docker compose up -d postgres
uv run alembic upgrade head
uv run uvicorn evidenceops.api.app:create_app --factory --port 8080
```

The durable local review path is Compose Postgres with `EVIDENCEOPS_CHECKPOINTER=postgres`, as set in `docker-compose.yml` for the API service. Unit tests keep `EVIDENCEOPS_CHECKPOINTER=memory`. Memory checkpoints are not restart-safe.

Live HIP/CTKG tests are marked `live` and skip unless those services are healthy.
