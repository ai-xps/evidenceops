"""Process runtime wiring adapters, gateway, cache, and settings."""

from __future__ import annotations

from dataclasses import dataclass

from evidenceops.application.graph.cache import ProvenanceCache
from evidenceops.config import Settings, get_settings
from evidenceops.integrations.claims import ReferenceClaimAssessor
from evidenceops.integrations.ctkg import HttpCtkgAdapter, MockCtkgAdapter
from evidenceops.integrations.hermes_assessor import HermesClaimAssessor
from evidenceops.integrations.hip import HttpHipAdapter, MockHipAdapter
from evidenceops.integrations.model_assessor import ModelClaimAssessor
from evidenceops.integrations.snowstorm import HttpSnowstormAdapter
from evidenceops.models.factory import build_provider
from evidenceops.models.provider import ModelProvider
from evidenceops.persistence.repositories import Repository
from evidenceops.tools.executor import ToolExecutor
from evidenceops.tools.gateway import PolicyGateway


@dataclass
class Runtime:
    settings: Settings
    hip: object
    ctkg: object
    assessor: object
    cache: ProvenanceCache
    provider: ModelProvider | None = None
    worker_mode: str = "offline_mock"


_RUNTIME: Runtime | None = None


def build_runtime(settings: Settings | None = None, *, hip_unavailable: bool = False) -> Runtime:
    settings = settings or get_settings()
    if settings.evidenceops_integration_mode == "live":
        hip: object = HttpHipAdapter(settings)
        if settings.evidenceops_terminology_mode == "snomed_uk":
            ctkg: object = HttpSnowstormAdapter(settings)
        else:
            ctkg = HttpCtkgAdapter(settings)
    else:
        hip = MockHipAdapter(unavailable=hip_unavailable)
        ctkg = MockCtkgAdapter()
    provider = None
    assessor: object = ReferenceClaimAssessor()
    if settings.evidenceops_worker_mode == "native_model":
        provider = build_provider(settings)
        if provider is None:
            raise RuntimeError("native_model mode requires a configured provider")
        assessor = ModelClaimAssessor(provider, worker_mode="native_model")
    elif settings.evidenceops_worker_mode == "hermes":
        assessor = HermesClaimAssessor()
    return Runtime(
        settings=settings,
        hip=hip,
        ctkg=ctkg,
        assessor=assessor,
        cache=ProvenanceCache(settings.evidenceops_cache_ttl_seconds),
        provider=provider,
        worker_mode=settings.evidenceops_worker_mode,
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
    assessor = runtime.assessor
    if runtime.worker_mode == "native_model" and runtime.provider is not None:
        assessor = ModelClaimAssessor(
            runtime.provider,
            repository=repository,
            worker_mode="native_model",
        )
    elif runtime.worker_mode == "hermes":
        assessor = HermesClaimAssessor(repository=repository)
    executor = ToolExecutor(
        hip=runtime.hip,
        ctkg=runtime.ctkg,
        assessor=assessor,
        repository=repository,
    )
    cache_enabled = runtime.settings.evidenceops_variant == "D"
    return PolicyGateway(
        executor,
        repository=repository,
        cache=runtime.cache,
        cache_enabled=cache_enabled,
    )
