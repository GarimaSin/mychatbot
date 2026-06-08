from __future__ import annotations

from fastapi import HTTPException, Request, status
from .redis_client import get_redis
from .settings import get_settings


async def enforce_rate_limit(request: Request) -> None:
    settings = get_settings()
    if settings.rate_limit_per_minute <= 0:
        return

    client_ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "unknown")
    client_ip = client_ip.split(",")[0].strip()
    key = f"rl:{client_ip}:{int(request.state.request_started_at // 60)}"

    redis = get_redis()
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, 70)

    if count > settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please slow down and try again shortly.",
        )
