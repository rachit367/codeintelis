"""Trace context propagation for request-to-agent correlation.

Uses Python contextvars to propagate trace IDs through async call chains.
Every log record within a request lifecycle carries the same trace_id,
enabling correlation of HTTP request -> service -> orchestrator -> agent calls.
"""

from __future__ import annotations

import logging
import uuid
from contextvars import ContextVar
from typing import Any


_trace_ctx: ContextVar[dict[str, str]] = ContextVar("trace_ctx", default={})


def set_trace_context(
    *,
    trace_id: str | None = None,
    user_id: str = "",
    project_id: str = "",
) -> None:
    """Set trace context for the current async task.

    Call from middleware (with trace_id) or from services (to enrich with
    user_id/project_id). Merges with existing context rather than replacing.
    """
    current = _trace_ctx.get().copy()
    if trace_id is not None:
        current["trace_id"] = trace_id
    if user_id:
        current["user_id"] = user_id
    if project_id:
        current["project_id"] = project_id
    _trace_ctx.set(current)


def get_trace_id() -> str:
    """Get the current trace ID, generating one if none exists."""
    ctx = _trace_ctx.get()
    if "trace_id" not in ctx:
        ctx = {**ctx, "trace_id": str(uuid.uuid4())}
        _trace_ctx.set(ctx)
    return ctx["trace_id"]


def get_trace_context() -> dict[str, str]:
    """Get the full trace context dict."""
    return _trace_ctx.get().copy()


class TraceContextFilter(logging.Filter):
    """Logging filter that injects trace context into every log record.

    Fields injected: trace_id, user_id, project_id (empty string if unset).
    """

    def filter(self, record: logging.LogRecord) -> bool:
        ctx = _trace_ctx.get()
        record.trace_id = ctx.get("trace_id", "")  # type: ignore[attr-defined]
        record.user_id = ctx.get("user_id", "")  # type: ignore[attr-defined]
        record.project_id = ctx.get("project_id", "")  # type: ignore[attr-defined]
        return True
