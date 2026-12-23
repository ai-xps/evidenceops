"""OpenTelemetry spans for API, graph, roles, and tools."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

_CONFIGURED = False


def configure_tracing() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    provider = TracerProvider()
    import os

    if os.getenv("EVIDENCEOPS_TRACE_CONSOLE") == "1":
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    _CONFIGURED = True


@contextmanager
def span(name: str, **attributes: object) -> Iterator[None]:
    tracer = trace.get_tracer("evidenceops")
    with tracer.start_as_current_span(name) as current:
        for key, value in attributes.items():
            current.set_attribute(key, str(value))
        yield
