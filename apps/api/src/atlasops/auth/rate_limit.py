"""Redis-backed fixed-window rate limiting for authentication endpoints."""
import logging

import redis
from fastapi import HTTPException, Request, status

from atlasops.config import get_settings

logger = logging.getLogger("atlasops.security")
AUTH_LIMIT = 10
AUTH_WINDOW_SECONDS = 60


def enforce_auth_rate_limit(request: Request) -> None:
    """Limit authentication attempts by client address and endpoint."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    key = f"atlasops:ratelimit:auth:{request.url.path}:{client_ip}"
    client = redis.Redis.from_url(
        settings.redis_url,
        socket_connect_timeout=0.5,
        socket_timeout=0.5,
    )
    try:
        count = client.incr(key)
        if count == 1:
            client.expire(key, AUTH_WINDOW_SECONDS)
    except redis.RedisError:
        logger.warning("Authentication rate limiter unavailable")
        if settings.app_env.lower() in {"production", "prod"}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication is temporarily unavailable",
            ) from None
        return
    finally:
        client.close()

    if count > AUTH_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts; try again shortly",
            headers={"Retry-After": str(AUTH_WINDOW_SECONDS)},
        )
