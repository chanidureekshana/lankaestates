import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.api.health import router as health_router
from app.api.openapi_docs import API_DESCRIPTION, TAGS, install_openapi_fixes
from app.api.v1.router import router as v1_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import request_context_middleware
from app.db.engine import dispose_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logger.info("startup", extra={"env": get_settings().app_env})
    yield
    dispose_engine()
    logger.info("shutdown")


def operation_id(route: APIRoute) -> str:
    """Plain operation ids (register, login, ...) keep generated client method names readable.
    They must be unique; tests/test_openapi.py checks this."""
    return route.name


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="lankaestates API",
        version="0.1.0",
        description=API_DESCRIPTION,
        openapi_tags=TAGS,
        docs_url="/docs",
        openapi_url="/api/v1/openapi.json",
        generate_unique_id_function=operation_id,
        lifespan=lifespan,
    )
    install_openapi_fixes(app)
    app.middleware("http")(request_context_middleware)
    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(v1_router, prefix="/api/v1")
    return app


app = create_app()
