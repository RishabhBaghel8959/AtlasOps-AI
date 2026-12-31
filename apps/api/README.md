# API application

## Local development (PowerShell)

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
$env:PYTHONPATH = "apps/api/src"
uvicorn atlasops.main:app --reload
```

Endpoints:
- `GET /health/live`: process liveness.
- `GET /health/ready`: application-process readiness only; dependency probes are added with the database integration.
- `GET /api/v1/health`: versioned API health response.

The current readiness endpoint does not claim PostgreSQL or Redis are healthy.
