"""FastAPI application entry point and operational middleware."""
import logging
from uuid import uuid4

import redis
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from atlasops.auth.router import router as auth_router
from atlasops.config import get_settings
from atlasops.db.session import SessionLocal
from atlasops.tenancy.router import router as tenancy_router

settings = get_settings()
logger = logging.getLogger("atlasops.api")

app = FastAPI(
    title=settings.app_name,
    description="Enterprise agentic intelligence and operations platform.",
    version="0.1.0",
    debug=settings.debug,
)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(tenancy_router, prefix=settings.api_v1_prefix)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Attach a server-generated correlation ID to every response."""
    request_id = str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return safe validation details without echoing submitted values."""
    details = [
        {
            "location": list(error.get("loc", ())),
            "message": error.get("msg", "Invalid value"),
            "type": error.get("type", "value_error"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "details": details,
                "request_id": getattr(request.state, "request_id", "unavailable"),
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a safe error envelope without leaking internal exception details."""
    request_id = getattr(request.state, "request_id", "unavailable")
    logger.exception("Unhandled API exception", extra={"request_id": request_id})
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected error occurred",
                "request_id": request_id,
            }
        },
    )


@app.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    """Indicate that the API process is alive."""
    return {"status": "alive"}


@app.get("/health/ready", tags=["health"])
def readiness() -> JSONResponse:
    """Probe PostgreSQL and Redis and return 503 when either is unavailable."""
    checks: dict[str, str] = {"database": "error", "redis": "error"}
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except SQLAlchemyError:
        logger.warning("Database readiness probe failed", exc_info=True)

    client = redis.Redis.from_url(
        settings.redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        client.ping()
        checks["redis"] = "ok"
    except redis.RedisError:
        logger.warning("Redis readiness probe failed", exc_info=True)
    finally:
        client.close()

    ready = all(value == "ok" for value in checks.values())
    return JSONResponse(
        status_code=200 if ready else 503,
        content={"status": "ready" if ready else "not_ready", "checks": checks},
    )


@app.get(f"{settings.api_v1_prefix}/health", tags=["health"])
async def api_health() -> dict[str, str]:
    """Versioned API health endpoint."""
    return {"service": "atlasops-api", "status": "ok", "version": app.version}
