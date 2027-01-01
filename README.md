# AtlasOps AI

**Enterprise Agentic Intelligence & Operations Platform**

AtlasOps AI is an enterprise operations platform designed to investigate operational incidents using controlled agentic workflows, enterprise knowledge retrieval, policy-enforced tools, human approvals, verification, and measurable evaluation.

> A feature is considered complete only when its implementation, automated tests, documentation, and CI checks are in place.

## Current status

| Area | Status |
|---|---|
| Phase 1.1 — Project foundation | Complete |
| Phase 1.2 — Database engineering | Complete |
| Phase 1.3 — Authentication | Complete |
| Phase 1.4 — Multi-tenancy and RBAC | Implemented; PostgreSQL RLS integration test added |
| Phase 1.5 — API hardening | Implemented |
| Phase 1 — Core platform | Awaiting final CI and local verification of the latest milestone |

## Technology stack

- **Backend:** Python 3.12, FastAPI, Pydantic 2
- **Database:** PostgreSQL 16, SQLAlchemy 2, Alembic, pgvector
- **Cache and rate limiting:** Redis
- **Object storage:** MinIO (S3-compatible)
- **Authentication:** JWT access tokens, opaque rotating refresh tokens, Argon2id password hashing
- **AI orchestration (planned):** LangGraph, LangChain
- **Model providers (planned):** Google Gemini and Ollama
- **Quality:** pytest, Ruff, GitHub Actions

## Architecture

The initial architecture is a modular monolith with separately runnable workers. Modules have explicit interfaces and can be extracted into services later if measured scaling or operational needs justify it.

~~~text
React / TypeScript (planned)
          |
       FastAPI
          |
  +-------+------------------+
  |       |                  |
Identity  Tenant/RBAC    Operations API
  |       |                  |
  +-------+------------------+
          |
 PostgreSQL + pgvector
          |
      Redis / MinIO

Planned application modules:
Agent orchestration | Knowledge/RAG | Tool execution
Human approvals      | Incident intelligence | Evaluation
~~~

## Quick start (Windows PowerShell)

### 1. Clone and configure

~~~powershell
git clone https://github.com/RishabhBaghel8959/AtlasOps-AI.git
cd AtlasOps-AI
Copy-Item .env.example .env
~~~

Set a unique local JWT_SECRET_KEY in .env. Never commit .env or production credentials.

### 2. Start infrastructure

~~~powershell
docker compose up -d postgres redis minio
docker compose ps
~~~

### 3. Install Python dependencies

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
~~~

### 4. Apply database migrations

~~~powershell
cd apps/api
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
cd ..\..
~~~

The expected latest revision is **0003_tenant_security (head)**.

### 5. Run the API

~~~powershell
$env:PYTHONPATH = "apps/api/src"
uvicorn atlasops.main:app --reload
~~~

- Swagger UI: http://127.0.0.1:8000/docs
- Liveness: http://127.0.0.1:8000/health/live
- Readiness: http://127.0.0.1:8000/health/ready
- Versioned health: http://127.0.0.1:8000/api/v1/health

Readiness returns HTTP 200 only when PostgreSQL and Redis respond successfully; otherwise it returns HTTP 503 with dependency check statuses.

## Authentication and tenant context

Authentication endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/auth/register | Register a user |
| POST | /api/v1/auth/login | Issue access and refresh tokens |
| POST | /api/v1/auth/refresh | Rotate refresh token |
| POST | /api/v1/auth/logout | Revoke refresh token |
| GET | /api/v1/auth/me | Get current user |

Organization endpoints:

| Method | Endpoint | Permission |
|---|---|---|
| POST | /api/v1/organizations | Authenticated user |
| GET | /api/v1/organizations | Authenticated user |
| GET | /api/v1/organizations/{id}/members | members:read |
| POST | /api/v1/organizations/{id}/members | members:manage |
| PATCH | /api/v1/organizations/{id}/members/{user_id}/role | members:manage |

For organization-scoped requests, send the selected organization in the X-Organization-ID header. The API verifies that the authenticated user is a member; a client-supplied organization ID is never treated as proof of access.

New organizations automatically grant the creator the Owner role. Members must already have an AtlasOps user account before they can be added.

## Security baseline

- Argon2id password hashing.
- Short-lived JWT access tokens and rotating opaque refresh tokens; only refresh-token digests are stored.
- Redis-backed authentication rate limiting (10 requests per 60-second window, per client IP and endpoint).
- Permission checks based on organization membership and role grants.
- PostgreSQL Row-Level Security (RLS) for organization-owned records, using transaction-local tenant context.
- Request correlation IDs and safe validation/internal-error responses.
- LLM outputs and retrieved content are treated as untrusted; deterministic policy checks will authorize future tool execution.

See the [Security Model](docs/security/security-model.md) for trust boundaries, RLS coverage, and limitations.

## Development and tests

~~~powershell
$env:PYTHONPATH = "apps/api/src"
pytest -v
ruff check .
~~~

The PostgreSQL RLS integration test must use a non-superuser database role without BYPASSRLS. After applying migrations, create the local test role by piping the setup script:

~~~powershell
Get-Content -Raw .\scripts\setup-rls-test-role.sql | docker compose exec -T postgres psql -U atlasops -d atlasops
$env:ATLASOPS_TEST_DATABASE_URL = "postgresql+psycopg://atlasops_app:atlasops-app-local-only@localhost:5432/atlasops"
pytest -v apps/api/tests/test_rls.py
~~~

GitHub Actions provisions PostgreSQL/pgvector and Redis, applies migrations, creates a non-bypass RLS test role, and runs lint and tests.

## Documentation

- [Development guide](docs/development.md)
- [Phase 1 completion and verification](docs/phase-1-completion.md)
- [Security model](docs/security/security-model.md)
- [Architecture overview](docs/architecture/overview.md)
- [API guide](apps/api/README.md)
- [Architecture decisions](docs/decisions/README.md)

## Engineering principles

1. Deny by default and authorize every tenant-scoped operation.
2. LLM output is untrusted input; models cannot grant their own permissions.
3. Sensitive tool actions require deterministic policy checks and explicit human approval.
4. Persist operational state and audit events in PostgreSQL; use Redis for ephemeral coordination.
5. Measure AI quality with versioned datasets and reproducible evaluation runs.
6. Do not claim production readiness without security, reliability, and performance evidence.
