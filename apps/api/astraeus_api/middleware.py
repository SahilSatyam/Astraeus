"""ASGI middleware: request_id, structlog binding."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from astraeus_contracts import ProblemDetails
from astraeus_observability import bind_request_context, clear_request_context
from opentelemetry import trace
from starlette.middleware.base import BaseHTTPMiddleware

from astraeus_api.errors import _current_trace_id, _problem_response

if TYPE_CHECKING:
    from starlette.middleware.base import RequestResponseEndpoint
    from starlette.requests import Request
    from starlette.responses import Response


_REQUEST_ID_HEADER = "x-request-id"
_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
_HEALTH_PATHS = frozenset(
    {"/health", "/healthz", "/readyz", "/version", "/metrics", "/health/live", "/health/ready"}
)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Bind request_id + trace_id to structlog context for the request scope."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(_REQUEST_ID_HEADER) or uuid.uuid4().hex

        span = trace.get_current_span()
        ctx = span.get_span_context() if span is not None else None
        trace_id = f"{ctx.trace_id:032x}" if ctx is not None and ctx.is_valid else None
        span_id = f"{ctx.span_id:016x}" if ctx is not None and ctx.is_valid else None

        bind_request_context(request_id=request_id, trace_id=trace_id, span_id=span_id)
        try:
            response = await call_next(request)
        finally:
            clear_request_context()

        response.headers[_REQUEST_ID_HEADER] = request_id
        return response


class ReadOnlyDemoMiddleware(BaseHTTPMiddleware):
    """Reject non-health mutating requests with RFC 7807 403 in read-only demo mode."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        settings = getattr(request.app.state, "settings", None)
        auth_settings = getattr(request.app.state, "auth_settings", None)
        read_only_demo = (
            bool(settings.read_only_demo)
            if settings is not None
            else bool(auth_settings is not None and auth_settings.read_only_demo)
        )
        if (
            read_only_demo
            and request.method.upper() in _MUTATING_METHODS
            and request.url.path not in _HEALTH_PATHS
        ):
            return _problem_response(
                ProblemDetails(
                    type="https://astraeus.dev/errors/astraeus.api.read_only_demo",
                    title="Forbidden",
                    status=403,
                    detail="Mutations are disabled in read-only demo mode.",
                    code="astraeus.api.read_only_demo",
                    instance=request.url.path,
                    trace_id=_current_trace_id(),
                )
            )
        return await call_next(request)
