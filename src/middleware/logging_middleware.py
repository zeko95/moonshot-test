import uuid
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.config import ProxyConfig
from src.shared.logging import get_logger

_SCRUBBED_HEADERS = {"authorization", "x-api-key", "cookie"}

logger = get_logger("logging_middleware")


class LoggingMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, config: ProxyConfig) -> None:
        super().__init__(app)
        self._max_bytes = config.LOG_BODY_MAX_BYTES

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        correlation_id = request.headers.get("x-correlation-id", str(uuid.uuid4()))
        request.state.correlation_id = correlation_id

        scrubbed_headers = {
            k: "[REDACTED]" if k.lower() in _SCRUBBED_HEADERS else v
            for k, v in request.headers.items()
        }

        logger.info(
            "Inbound request",
            extra={
                "correlation_id": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "content_length": request.headers.get("content-length"),
                "headers": scrubbed_headers,
            },
        )

        response = await call_next(request)

        logger.info(
            "Outbound response",
            extra={
                "correlation_id": correlation_id,
                "status_code": response.status_code,
            },
        )

        response.headers["x-correlation-id"] = correlation_id
        return response
