from functools import lru_cache

from redis import Redis
from redis.asyncio import from_url

from app.core.config import get_settings


async def check_redis() -> None:
    """Raises if Redis cannot be reached."""
    client = from_url(
        get_settings().redis_url,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    try:
        await client.ping()
    finally:
        await client.aclose()


@lru_cache
def get_redis() -> Redis:
    """Shared synchronous client (used by rate limiting from plain `def` endpoints)."""
    return Redis.from_url(
        get_settings().redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
        decode_responses=True,
    )
