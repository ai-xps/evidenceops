"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from evidenceops.api.middleware import OperationalControlsMiddleware
from evidenceops.api.routes_health import router as health_router
from evidenceops.api.routes_reviews import router as reviews_router
from evidenceops.api.routes_tasks import router as tasks_router
from evidenceops.config import get_settings
from evidenceops.observability.logging import configure_logging, log_event
from evidenceops.observability.tracing import configure_tracing
from evidenceops.persistence.session import create_schema, init_engine
from evidenceops.runtime import build_runtime, set_runtime


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Log process start and stop. Uvicorn maps SIGTERM onto this shutdown path."""

    log_event("api_started", clinical_use=False)
    yield
    log_event("api_stopped", clinical_use=False)


def create_app(*, database_url: str | None = None) -> FastAPI:
    settings = get_settings()
    configure_logging()
    configure_tracing()
    init_engine(database_url or settings.evidenceops_database_url)
    create_schema()
    set_runtime(build_runtime(settings))
    from evidenceops.api.deps import get_task_service
    from evidenceops.persistence.repositories import Repository
    from evidenceops.persistence.session import session_scope

    with session_scope() as session:
        get_task_service().reconcile_pending_resumes(Repository(session))

    app = FastAPI(
        title="AI-XPS EvidenceOps",
        version="0.1.0",
        description="Synthetic evidence-operations service. Not clinically validated.",
        lifespan=lifespan,
    )
    app.add_middleware(OperationalControlsMiddleware)
    app.include_router(health_router)
    app.include_router(tasks_router)
    app.include_router(reviews_router)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        # Pydantic field validators can put a ValueError in ctx. Encode it so
        # invalid partition queries fail closed as 422 rather than 500.
        return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})

    @app.exception_handler(Exception)
    async def unhandled(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": "internal error"})

    return app
