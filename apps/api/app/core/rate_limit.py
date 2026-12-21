"""Fixed-window rate limiting backed by Redis.

Behind a load balancer, OPS must make uvicorn trust the proxy's forwarded headers
(--proxy-headers and --forwarded-allow-ips), otherwise every request appears to come from
the proxy and the per-IP limits would hit everyone at once.
"""

import hashlib
import logging
from collections.abc import Callable

from fastapi import Request
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.redis import get_redis

logger = logging.getLogger(__name__)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def key_fingerprint(value: str) -> str:
    """Short hash so personal data (an email) never appears in Redis keys."""
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def hit(key: str, limit: int, window_seconds: int) -> None:
    """Counts one attempt. Raises a 429 AppError when more than `limit` happen in the window."""
    if not get_settings().rate_limit_enabled:
        return

    redis_key = f"rl:{key}"
    try:
        pipe = get_redis().pipeline()
        pipe.incr(redis_key)
        pipe.expire(redis_key, window_seconds, nx=True)  # starts the window on the first hit
        pipe.ttl(redis_key)
        count, _, ttl = pipe.execute()
    except RedisError:
        # Fail open: a Redis outage must not lock every user out. OPS alerts on this log line.
        logger.error("rate_limit_unavailable", exc_info=True)
        return

    if int(count) > limit:
        retry_after = max(int(ttl), 1)
        raise AppError(
            "rate_limited",
            "Too many attempts. Please wait a little and try again.",
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )


def limit_by_ip(name: str, limit: int, window_seconds: int) -> Callable[[Request], None]:
    """Dependency factory: `dependencies=[Depends(limit_by_ip("login", 30, 300))]`."""

    def dependency(request: Request) -> None:
        hit(f"{name}:ip:{client_ip(request)}", limit, window_seconds)

    return dependency
