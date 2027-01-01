# AtlasOps API

FastAPI application, identity, tenant authorization, and operational endpoints.

## Local development (PowerShell)

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
$env:PYTHONPATH = "apps/api/src"
uvicorn atlasops.main:app --reload
~~~

Start local services and apply migrations:

~~~powershell
docker compose up -d postgres redis
cd apps/api
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
cd ..\..
~~~

Expected current revision: **0003_tenant_security (head)**.

## Authentication

All authentication endpoints are under /api/v1/auth:

- **POST /register:** create a user account. Passwords require at least 12 characters.
- **POST /login:** issue a short-lived JWT access token and opaque refresh token.
- **POST /refresh:** rotate a refresh token; the previous token cannot be reused.
- **POST /logout:** revoke the supplied refresh token for the authenticated user.
- **GET /me:** return the authenticated user's public profile.

Passwords use Argon2id. Only SHA-256 digests of refresh tokens are persisted. Access tokens use HS256 and expire after 15 minutes by default; refresh tokens expire after 7 days. Configure JWT_SECRET_KEY, ACCESS_TOKEN_EXPIRE_MINUTES, and REFRESH_TOKEN_EXPIRE_DAYS in the root .env. Production rejects the known development secret.

Authentication endpoints are limited to 10 requests per 60-second window, per client IP and endpoint, using Redis. If Redis is unavailable, local development logs a warning and continues; production fails closed with HTTP 503.

## Organizations and RBAC

All organization endpoints are under /api/v1/organizations.

- **POST /**: create an organization; the creator becomes its Owner.
- **GET /**: list organizations where the current user has membership.
- **GET /{organization_id}/members**: list members; requires members:read.
- **POST /{organization_id}/members**: add an existing user as Admin, Operator, or Viewer; requires members:manage.
- **PATCH /{organization_id}/members/{user_id}/role**: change a member's role; requires members:manage.

Send X-Organization-ID: <organization UUID> with organization-scoped requests. The API checks membership before setting the tenant context. The Owner role cannot be assigned through member-management endpoints or demoted through the role endpoint. Only an Owner can grant the Admin role or manage an existing Admin role.

Built-in roles and their intended access:

| Role | Access |
|---|---|
| Owner | Full organization permissions |
| Admin | Organization and member administration, operational permissions |
| Operator | Read/write operational and document permissions; agent execution |
| Viewer | Read-only operational, document, agent, approval and audit permissions |

Permission codes are stored in the database and checked by FastAPI dependencies. Current member-management routes enforce members:read and members:manage; the remaining permission codes establish the baseline for subsequent modules.

Organization membership is not inferred from a request body or URL. The organization header selects context only; it never grants access.

## PostgreSQL Row-Level Security

Migration 0003_tenant_security enables and forces RLS on:

- memberships
- incidents, documents, agent_runs, audit_logs
- document_versions, document_chunks
- agent_steps, tool_executions, approval_requests

The authenticated-user dependency sets app.current_user using transaction-local set_config. The organization membership dependency verifies membership and then sets app.current_organization, also transaction-locally. RLS policies use these values to filter rows. Missing tenant context produces no visible tenant-owned rows and rejects writes.

Transaction-local settings are important with pooled connections: context does not intentionally persist after the transaction ends. Application queries must still use explicit organization filters and permission checks; RLS is defense in depth.

The integration test apps/api/tests/test_rls.py requires a non-superuser role without BYPASSRLS. For local testing, run scripts/setup-rls-test-role.sql as the local postgres superuser and set ATLASOPS_TEST_DATABASE_URL to the atlasops_app connection string. CI provisions the same kind of role.

## API hardening

- **GET /health/live:** process liveness.
- **GET /health/ready:** PostgreSQL and Redis dependency probes; HTTP 503 if either fails.
- **GET /api/v1/health:** versioned API health.
- Responses include an X-Request-ID correlation header.
- Validation and unexpected errors use safe error envelopes; internal exception details are logged server-side.
- Organization and member list endpoints support bounded limit (1–100) and offset pagination.

## Tests

~~~powershell
$env:PYTHONPATH = "apps/api/src"
pytest -v
ruff check .
~~~

To run PostgreSQL RLS integration locally after migrations:

~~~powershell
Get-Content -Raw .\scripts\setup-rls-test-role.sql | docker compose exec -T postgres psql -U atlasops -d atlasops
$env:ATLASOPS_TEST_DATABASE_URL = "postgresql+psycopg://atlasops_app:atlasops-app-local-only@localhost:5432/atlasops"
pytest -v apps/api/tests/test_rls.py
~~~
