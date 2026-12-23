"""OpenAI-compatible chat adapter. Used for local Ollama and other explicit endpoints."""

from __future__ import annotations

import time
from typing import Any

import httpx

from evidenceops.models.contracts import ModelRequest, ModelResponse
from evidenceops.models.provider import ModelProviderError


class OpenAICompatProvider:
    """Call one configured OpenAI-compatible endpoint. No silent failover."""

    def __init__(
        self,
        *,
        name: str,
        model: str,
        base_url: str,
        api_key: str = "",
        timeout_seconds: float = 30,
    ) -> None:
        if not model:
            raise ModelProviderError("missing_model", "model name is required")
        if not base_url:
            raise ModelProviderError("missing_base_url", "model base URL is required")
        self.name = name
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key
        self.timeout_seconds = timeout_seconds

    def complete(self, request: ModelRequest) -> ModelResponse:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [item.model_dump() for item in request.messages],
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "max_tokens": request.max_output_tokens,
        }
        started = time.perf_counter()
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
                timeout=request.timeout_seconds or self.timeout_seconds,
            )
        except httpx.TimeoutException as exc:
            raise ModelProviderError("timeout", "model provider timed out") from exc
        except httpx.HTTPError as exc:
            raise ModelProviderError("unavailable", "model provider is unavailable") from exc
        latency_ms = (time.perf_counter() - started) * 1000
        if response.status_code == 429:
            raise ModelProviderError("rate_limit", "model provider rate limited the request")
        if response.status_code >= 400:
            raise ModelProviderError("provider_error", f"model provider HTTP {response.status_code}")
        body = response.json()
        choices = body.get("choices") or []
        if not choices:
            raise ModelProviderError("malformed", "model provider returned no choices")
        message = (choices[0] or {}).get("message") or {}
        text = str(message.get("content") or "")
        usage = body.get("usage") or {}
        return ModelResponse(
            provider=self.name,
            model=str(body.get("model") or self.model),
            request_id=str(body.get("id") or ""),
            finish_reason=str((choices[0] or {}).get("finish_reason") or ""),
            text=text,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            latency_ms=latency_ms,
            raw_usage={"prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens")},
        )
