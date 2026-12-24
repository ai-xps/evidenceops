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
uv run uvicorn evidenceops.api.app:create_app --factory --port 8081
```

Port `8080` is occupied on the authoring machine. The operator API uses `8081`. Compose publishes the mock API on host port `8081`.

The durable local review path is Compose Postgres with `EVIDENCEOPS_CHECKPOINTER=postgres`, as set in `docker-compose.yml` for the API service. Unit tests keep `EVIDENCEOPS_CHECKPOINTER=memory`. Memory checkpoints are not restart-safe.

Live operator loop:

```bash
# HIP on 8000, CTKG on 8001, optional Snowstorm on 8088
bash scripts/run_local_loop.sh
```

Live HIP/CTKG tests are marked `live` and skip unless those services are healthy:

```bash
# HIP on 8000 and CTKG on 8001 must already be running.
uv run pytest -q tests/integration/test_live_hip_ctkg.py tests/integration/test_live_c17_review.py
```

Claim reviews retrieve with `claim_text`. Live EvidenceOps prefers HIP `POST /retrieve`. The published SYN-042 review question still abstains on live HIP `/ask`.

Default terminology remains synthetic CTKG. Licensed UK SNOMED CT is the featured opt-in path. Keep `EVIDENCEOPS_TERMINOLOGY_MODE=ctkg` unless Snowstorm is loaded from TRUD item 101 and the local map exists. See [SNOMED_UK.md](SNOMED_UK.md).

The local deterministic entry point is `bash scripts/validate.sh`. Nightly CI is defined in `.github/workflows/nightly.yml` and stays mock/offline.
