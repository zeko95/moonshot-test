import time
import uuid
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.shared.logging import get_logger

logger = get_logger("audit")


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.monotonic()
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)

        latency_ms = int((time.monotonic() - start) * 1000)
        correlation_id = getattr(request.state, "correlation_id", None)
        operation = getattr(request.state, "operation_type", None)

        if response.status_code == 400:
            validation_outcome = "rejected"
        elif response.status_code >= 500:
            validation_outcome = "upstream_error"
        else:
            validation_outcome = "ok"

        logger.info(
            "Audit",
            extra={
                "requestId": request_id,
                "correlationId": correlation_id,
                "operation": operation,
                "latencyMs": latency_ms,
                "upstreamStatus": response.status_code,
                "validationOutcome": validation_outcome,
            },
        )

        return response
