import logging

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.redis import check_redis
from app.db.engine import check_database

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str


class ReadyResponse(BaseModel):
    status: str
    checks: dict[str, str]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness: the process is up. Touches no dependency."""
    return HealthResponse(status="ok")


@router.get("/ready", response_model=ReadyResponse, responses={503: {"model": ReadyResponse}})
async def ready() -> JSONResponse:
    """Readiness: the database and Redis answer. Failure details go to logs, not the response."""
    checks = {"database": "ok", "redis": "ok"}

    try:
        await run_in_threadpool(check_database)
    except Exception:
        logger.warning("readiness_database_failed", exc_info=True)
        checks["database"] = "unavailable"

    try:
        await check_redis()
    except Exception:
        logger.warning("readiness_redis_failed", exc_info=True)
        checks["redis"] = "unavailable"

    is_ready = all(value == "ok" for value in checks.values())
    return JSONResponse(
        status_code=200 if is_ready else 503,
        content={"status": "ok" if is_ready else "unavailable", "checks": checks},
    )
