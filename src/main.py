from fastapi import FastAPI

from src.adapters.sports.abs_sports_provider import AbstractSportsProvider
from src.bootstrap import create_adapter
from src.config import ProxyConfig
from src.entrypoints.proxy_api.proxy_api import router as proxy_router
from src.middleware.audit_middleware import AuditMiddleware
from src.middleware.logging_middleware import LoggingMiddleware


def create_app(adapter: AbstractSportsProvider | None = None) -> FastAPI:
    config = ProxyConfig()
    app = FastAPI(title="Moonshot Proxy")

    # Middleware order: last added = outermost (first to receive requests).
    # LoggingMiddleware must be outermost so it injects correlation_id
    # before AuditMiddleware reads it.
    app.add_middleware(AuditMiddleware)
    app.add_middleware(LoggingMiddleware, config=config)

    app.include_router(proxy_router, prefix="/proxy")

    app.state.adapter = adapter if adapter is not None else create_adapter(config)

    return app


app = create_app()
