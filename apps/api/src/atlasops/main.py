"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from atlasops.auth.router import router as auth_router
from atlasops.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Enterprise agentic intelligence and operations platform.",
    version="0.1.0",
    debug=settings.debug,
)

app.include_router(auth_router, prefix=settings.api_v1_prefix)


@app.get("/health/live", tags=["health"])
async def liveness() -> dict[str, str]:
    """Indicate that the API process is alive."""
    return {"status": "alive"}


@app.get("/health/ready", tags=["health"])
async def readiness() -> JSONResponse:
    """Basic process readiness; dependency probes will be added in a later milestone."""
    return JSONResponse(
        status_code=200,
        content={"status": "ready", "checks": {"application": "ok"}},
    )


@app.get(f"{settings.api_v1_prefix}/health", tags=["health"])
async def api_health() -> dict[str, str]:
    """Versioned API health endpoint."""
    return {"service": "atlasops-api", "status": "ok", "version": app.version}
