# AtlasOps AI Security Model

## Security objectives

- Deny by default.
- Authenticate users and authorize every organization-scoped operation.
- Prevent accidental cross-tenant reads and writes at both API and database layers.
- Treat LLM output, retrieved text, uploaded files, and tool arguments as untrusted.
- Keep authorization and approval logic deterministic and outside prompts.
- Minimize secrets and sensitive data exposure.
- Record security-relevant decisions as audit events.

## Identity and authentication

- Passwords are hashed with Argon2id.
- Access tokens are short-lived JWTs (15 minutes by default).
- Refresh tokens are high-entropy opaque values; only SHA-256 digests are stored.
- Refresh rotates the token and revokes the previous session. Reuse of a rotated token is rejected.
- Logout revokes the supplied refresh token.
- Authentication endpoints use Redis-backed per-IP/per-endpoint rate limits.
- Production fails closed if the rate limiter is unavailable and rejects the known development JWT secret.

Access tokens remain valid until their expiry after logout. The short lifetime limits this exposure; server-side access-token revocation/denylisting is not yet implemented.

## Organization tenancy and RBAC

A user may belong to multiple organizations. Organization-scoped requests carry an X-Organization-ID selector. This value is not trusted by itself: the API resolves a matching membership for the authenticated user before accepting the context.

Built-in roles are Owner, Admin, Operator, and Viewer. Permissions are stored as explicit codes and assigned to roles in the migration. The API currently enforces member read/manage permissions. Other permission codes are prepared for incident, document, agent, approval, and audit modules as those APIs are implemented.

Only an Owner can grant the Admin role. The Owner role cannot be assigned through member management or changed through the role endpoint. Membership creation is limited to existing AtlasOps accounts; invitation and email-verification workflows are not implemented.

## PostgreSQL RLS

Migration 0003_tenant_security enables and forces row-level security on memberships and all current tenant-owned operational/document/agent tables:

- Direct organization_id policies: incidents, documents, agent runs, audit logs.
- Parent-derived policies: document versions/chunks, agent steps, tool executions, approval requests.
- Membership policy: the authenticated user can bootstrap their own membership lookup; after organization context is established, membership rows for that organization are visible.

The API sets app.current_user and app.current_organization using PostgreSQL set_config(..., true), which scopes the values to the current transaction. This avoids intentionally carrying tenant context across pooled-connection transactions.

**RLS limitation:** PostgreSQL custom settings are application context, not cryptographic identity. A database principal capable of issuing arbitrary SQL can set custom settings itself. RLS protects against omitted tenant predicates and accidental query paths; it does not replace parameterized SQL, application authorization, least-privilege database credentials, or protection against SQL injection.

The PostgreSQL integration test checks tenant-filtered incident reads, no-context visibility, and cross-tenant write rejection. CI provisions PostgreSQL/pgvector and runs migrations before the tests.

## API hardening

- Readiness checks PostgreSQL and Redis and returns 503 when a dependency is unavailable.
- Request IDs are generated for correlation and returned in X-Request-ID.
- Validation errors and unhandled exceptions use safe response envelopes.
- Organization and member listings have bounded pagination.
- Authentication rate limiting is Redis-backed.

## Agent and tool trust boundaries

- Browser input is untrusted.
- Uploaded documents and retrieved passages are evidence, not instructions.
- Model responses and tool arguments are untrusted until schema and policy validation succeeds.
- The model cannot grant its own permissions.
- Tool execution must recheck user, tenant, action, resource, idempotency, and approval immediately before execution.
- No arbitrary shell, SQL, filesystem, browser, or network access is exposed to an agent by default.

High-impact actions will require an approval record bound to the exact action payload, resource, tenant, requester, and expiry. Tool execution and approval APIs are planned for later phases; the presence of persistence models alone does not mean those workflows are active.

## Production verification still required

Before a production-readiness claim, complete threat modeling, dependency and container scanning, secret scanning, access-token revocation strategy, email verification and account recovery, invitation lifecycle, audit integrity controls, rate-limit abuse testing, RLS coverage review for every new table, prompt-injection testing, load testing, backup/restore drills, and deployment hardening.
