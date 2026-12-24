"""Select exactly one configured provider. Never fail over silently."""

from __future__ import annotations

from evidenceops.config import Settings
from evidenceops.models.fake import FakeModelProvider
from evidenceops.models.openai_compat import OpenAICompatProvider
from evidenceops.models.provider import ModelProvider, ModelProviderError


def build_provider(settings: Settings) -> ModelProvider | None:
    if settings.evidenceops_worker_mode != "native_model":
        return None
    provider = (settings.evidenceops_model_provider or "").strip()
    model = (settings.evidenceops_model_name or "").strip()
    if provider == "fake":
        return FakeModelProvider()
    if not provider or not model:
        raise ModelProviderError(
            "missing_credentials",
            "native_model mode requires EVIDENCEOPS_MODEL_PROVIDER and EVIDENCEOPS_MODEL_NAME",
        )
    if provider == "ollama":
        base = settings.evidenceops_model_base_url or "http://127.0.0.1:11434/v1"
        return OpenAICompatProvider(
            name="ollama",
            model=model,
            base_url=base,
            timeout_seconds=settings.evidenceops_model_timeout_seconds,
        )
    if provider == "openai_compat":
        if not settings.evidenceops_model_base_url:
            raise ModelProviderError("missing_base_url", "openai_compat requires EVIDENCEOPS_MODEL_BASE_URL")
        return OpenAICompatProvider(
            name="openai_compat",
            model=model,
            base_url=settings.evidenceops_model_base_url,
            api_key=settings.evidenceops_model_api_key,
            timeout_seconds=settings.evidenceops_model_timeout_seconds,
        )
    if provider == "mlx":
        # Local MLX is reached through mlx_lm.server. Default port 8082 avoids the
        # EvidenceOps API on 8080/8081. Missing server fails closed; no silent Ollama fallback.
        base = settings.evidenceops_model_base_url or "http://127.0.0.1:8082/v1"
        return OpenAICompatProvider(
            name="mlx",
            model=model,
            base_url=base,
            timeout_seconds=settings.evidenceops_model_timeout_seconds,
        )
    raise ModelProviderError("unknown_provider", f"unsupported model provider {provider}")
