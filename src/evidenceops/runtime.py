"""Process runtime wiring adapters, gateway, cache, and settings."""

from __future__ import annotations

from dataclasses import dataclass

from evidenceops.application.graph.cache import ProvenanceCache
from evidenceops.config import Settings, get_settings
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import HttpCtkgAdapter, MockCtkgAdapter
from evidenceops.integrations.hip import HttpHipAdapter, MockHipAdapter
from evidenceops.persistence.repositories import Repository
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway


@dataclass
class Runtime:
    settings: Settings
    hip: object
    ctkg: object
    assessor: ReferenceClaimAssessor
    cache: ProvenanceCache


_RUNTIME: Runtime | None = None


def build_runtime(settings: Settings | None = None, *, hip_unavailable: bool = False) -> Runtime:
    settings = settings or get_settings()
    if settings.evidenceops_integration_mode == "live":
        hip: object = HttpHipAdapter(settings)
        ctkg: object = HttpCtkgAdapter(settings)
    else:
        hip = MockHipAdapter(unavailable=hip_unavailable)
        ctkg = MockCtkgAdapter()
    return Runtime(
        settings=settings,
        hip=hip,
        ctkg=ctkg,
        assessor=ReferenceClaimAssessor(),
        cache=ProvenanceCache(settings.evidenceops_cache_ttl_seconds),
    )


def set_runtime(runtime: Runtime) -> None:
    global _RUNTIME
    _RUNTIME = runtime


def get_runtime() -> Runtime:
    global _RUNTIME
    if _RUNTIME is None:
        _RUNTIME = build_runtime()
    return _RUNTIME


def gateway_for(repository: Repository | None, runtime: Runtime | None = None) -> PolicyGateway:
    runtime = runtime or get_runtime()
    executor = ToolExecutor(
        hip=runtime.hip,
        ctkg=runtime.ctkg,
        assessor=runtime.assessor,
        repository=repository,
    )
    cache_enabled = runtime.settings.evidenceops_variant == "D"
    return PolicyGateway(
        executor,
        repository=repository,
        cache=runtime.cache,
        cache_enabled=cache_enabled,
    )
