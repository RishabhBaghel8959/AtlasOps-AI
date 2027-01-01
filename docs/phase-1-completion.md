# Phase 1 — Core Platform Foundation

## Goal

Establish the secure, testable backend foundation required before implementing agent orchestration, knowledge retrieval, and operational workflows.

## Milestone status

### 1.1 Project foundation — implemented

- Python 3.12 and FastAPI application structure.
- Typed configuration and environment example.
- Docker Compose services for PostgreSQL/pgvector, Redis, and MinIO.
- CI workflow and architecture decision records.
- Liveness and versioned health endpoints.

### 1.2 Database engineering — implemented

- SQLAlchemy 2 declarative base, UUID identifiers, and timestamps.
- Identity models: organizations, users, roles, permissions, memberships.
- Knowledge models: documents, versions, and 768-dimensional chunks.
- Operations models: incidents and audit logs.
- Agent persistence models: runs, steps, tool executions, and approvals.
- Alembic migrations for the initial schema.

### 1.3 Authentication — implemented

- User registration and login.
- Argon2id password hashing.
- Short-lived HS256 JWT access tokens.
- Opaque refresh tokens with persisted SHA-256 digests.
- Refresh rotation, replay rejection, logout, and current-user endpoint.
- Production validation for the development JWT secret.

### 1.4 Multi-tenancy and RBAC — implemented

- Organization creation automatically grants the creator the Owner role.
- Organization membership listing and member administration.
- Built-in Owner, Admin, Operator, and Viewer roles.
- Permission-code grants and dependency-based enforcement for member administration.
- Organization selection through X-Organization-ID, followed by server-side membership verification.
- PostgreSQL RLS enabled and forced for membership, incident, document, agent-run, audit, and child workflow/document tables.
- Transaction-local user and organization context.
- PostgreSQL integration test for tenant read isolation and cross-tenant write rejection.

### 1.5 API hardening — implemented

- PostgreSQL and Redis readiness probes.
- Server-generated request IDs returned in X-Request-ID.
- Safe validation and unhandled-exception response envelopes.
- Redis-backed authentication rate limiting.
- Bounded limit/offset pagination for organization and member lists.
- GitHub Actions provisions PostgreSQL/pgvector and Redis, applies migrations, and runs tests and lint.

## Database migration head

The expected migration head after applying all migrations is **0003_tenant_security**.

Run from apps/api:

~~~powershell
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
~~~

## Verification commands

From the repository root:

~~~powershell
$env:PYTHONPATH = "apps/api/src"
pytest -v
ruff check .
~~~

The PostgreSQL RLS integration test must run as a non-superuser without BYPASSRLS. After starting PostgreSQL and applying migrations, provision the local test role:

~~~powershell
Get-Content -Raw .\scripts\setup-rls-test-role.sql | docker compose exec -T postgres psql -U atlasops -d atlasops
$env:ATLASOPS_TEST_DATABASE_URL = "postgresql+psycopg://atlasops_app:atlasops-app-local-only@localhost:5432/atlasops"
pytest -v apps/api/tests/test_rls.py
~~~

CI always provisions a non-bypass test role and runs the PostgreSQL RLS integration test. A skipped local integration test is not evidence that RLS passed.

## Exit criteria

Phase 1 can be declared verified complete when:

1. Alembic reports 0003_tenant_security (head).
2. The full pytest suite passes, including the PostgreSQL RLS integration test.
3. Ruff reports no lint errors.
4. GitHub Actions completes successfully for the latest commit.

The implementation is in place; the exit criteria must be confirmed against the latest workflow and the developer's local environment before calling the phase verified complete.

## Known boundaries

Phase 1 establishes the security and API foundation. It does not yet include agent execution, document ingestion, incident APIs, approval workflows, frontend screens, invitation/email verification, access-token denylisting, or production deployment. Persistence models for later modules are not equivalent to implemented workflows.
