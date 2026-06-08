from __future__ import annotations

import redis.asyncio as redis
from .settings import Settings

_client: redis.Redis | None = None


async def connect_redis(settings: Settings) -> None:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
        await _client.ping()


async def close_redis() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


def get_redis() -> redis.Redis:
    if _client is None:
        raise RuntimeError("Redis client is not initialized")
    return _client
