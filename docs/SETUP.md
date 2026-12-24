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

Live HIP/CTKG tests are marked `live` and skip unless those services are healthy:

```bash
# HIP on 8000 and CTKG on 8001 must already be running.
uv run pytest -q tests/integration/test_live_hip_ctkg.py tests/integration/test_live_c17_review.py
```

Claim reviews retrieve with `claim_text`. The published SYN-042 review question still abstains on live HIP `/ask`.

The local deterministic entry point is `bash scripts/validate.sh`. Nightly CI is defined in `.github/workflows/nightly.yml` and stays mock/offline.
