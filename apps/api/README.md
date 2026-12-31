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

## Database setup

Start the local PostgreSQL + pgvector service from the repository root:

```powershell
docker compose up -d postgres
```

Run the initial schema migration from the API directory:

```powershell
cd apps/api
alembic -c alembic.ini upgrade head
cd ../..
```

Inspect migration state:

```powershell
cd apps/api
alembic -c alembic.ini current
alembic -c alembic.ini history
cd ../..
```

The initial migration creates organization and identity tables, RBAC role/permission mappings, documents and 768-dimensional vector chunks, incidents, agent workflow records, approvals, tool execution records, and audit logs.

The embedding dimension is currently 768 for the planned BAAI/bge-base-en-v1.5 embedding model. A model/dimension change requires a migration and retrieval re-benchmark.

## API endpoints

- `GET /health/live`: process liveness.
- `GET /health/ready`: application-process readiness only; dependency probes are added with database integration.
- `GET /api/v1/health`: versioned API health response.

The current readiness endpoint does not claim PostgreSQL or Redis are healthy.
