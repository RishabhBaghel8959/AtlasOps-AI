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

Run migrations from the API directory:

```powershell
cd apps/api
alembic -c alembic.ini upgrade head
alembic -c alembic.ini current
cd ../..
```

The initial migration creates organization and identity tables, RBAC role/permission mappings, documents and 768-dimensional vector chunks, incidents, agent workflow records, approvals, tool execution records, and audit logs. The second migration adds persisted authentication sessions for refresh-token rotation.

The embedding dimension is currently 768 for the planned BAAI/bge-base-en-v1.5 embedding model. A model/dimension change requires a migration and retrieval re-benchmark.

## Authentication API

All authentication endpoints are under `/api/v1/auth`:

- `POST /register`: create an account. Passwords require at least 12 characters.
- `POST /login`: verify credentials and issue a short-lived JWT access token plus an opaque refresh token.
- `POST /refresh`: rotate a refresh token. The previous token is revoked and cannot be reused.
- `POST /logout`: authenticated endpoint that revokes the supplied refresh token.
- `GET /me`: return the authenticated user's public profile.

Passwords are hashed with Argon2id. Only SHA-256 digests of refresh tokens are persisted. Access tokens use HS256 and expire after 15 minutes by default; refresh tokens expire after 7 days by default. Configure `JWT_SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, and `REFRESH_TOKEN_EXPIRE_DAYS` in the root `.env` file. Production startup rejects the known development secret.

Registration currently creates a user account only. Organization membership provisioning and permission enforcement are a subsequent milestone; authentication alone does not grant tenant access. Access tokens remain valid until expiry after logout, so keep their lifetime short and do not use them as long-lived credentials.

## Health endpoints

- `GET /health/live`: process liveness.
- `GET /health/ready`: application-process readiness only; dependency probes are added with database integration.
- `GET /api/v1/health`: versioned API health response.

The current readiness endpoint does not claim PostgreSQL or Redis are healthy.
