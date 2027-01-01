# Development Guide

## Prerequisites

- Python 3.12
- Docker Desktop with Compose
- Git
- Node.js LTS when the web application is introduced

## Environment

1. Copy .env.example to .env.
2. Replace local placeholder secrets, especially JWT_SECRET_KEY.
3. Keep .env out of Git.
4. Never use the development database password or MinIO credentials in production.

## Infrastructure

From the repository root:

~~~powershell
docker compose up -d postgres redis minio
docker compose ps
~~~

## Python environment and API

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
$env:PYTHONPATH = "apps/api/src"
uvicorn atlasops.main:app --reload
~~~

Swagger UI is available at http://127.0.0.1:8000/docs.

## Database migrations

Run from apps/api:

~~~powershell
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
~~~

Current expected head: **0003_tenant_security**.

## Tests and lint

From the repository root:

~~~powershell
$env:PYTHONPATH = "apps/api/src"
pytest -v
ruff check .
~~~

The PostgreSQL RLS integration test must connect as a non-superuser without BYPASSRLS. After migrations, provision a local test role and run:

~~~powershell
Get-Content -Raw .\scripts\setup-rls-test-role.sql | docker compose exec -T postgres psql -U atlasops -d atlasops
$env:ATLASOPS_TEST_DATABASE_URL = "postgresql+psycopg://atlasops_app:atlasops-app-local-only@localhost:5432/atlasops"
pytest -v apps/api/tests/test_rls.py
~~~

## Tenant-aware API calls

Authenticate to obtain an access token. Create an organization with POST /api/v1/organizations; the creator becomes Owner. For member and future tenant-scoped APIs, include both:

- Authorization: Bearer <access_token>
- X-Organization-ID: <organization UUID>

The organization ID is only a selector. The API checks the user's membership and permission before continuing.

## CI

GitHub Actions installs the project, runs Ruff, starts PostgreSQL/pgvector and Redis service containers, applies all Alembic migrations, provisions a non-superuser database role without BYPASSRLS, and runs pytest including the RLS integration test.

## Contribution workflow

- Group related changes into a small number of meaningful commits (roughly 3–4 per milestone).
- Add tests for new behavior and security boundaries.
- Add or update migrations for schema changes; do not edit applied migrations.
- Update API and architecture documentation when behavior changes.
- Do not claim a feature complete until its tests and CI checks pass.
