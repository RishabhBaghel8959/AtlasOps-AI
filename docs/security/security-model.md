# Security Model

## Baseline principles

- Deny by default.
- Enforce tenant membership and resource-level authorization server-side.
- Treat LLM output, retrieved text, uploaded files and tool arguments as untrusted.
- Keep authorization and approval logic deterministic and outside prompts.
- Minimize secrets and sensitive data exposure.
- Record security-relevant decisions in append-only audit events.

## Identity and tenancy

Users authenticate through the API. Organization membership determines tenant context. A tenant identifier supplied in a request body or query parameter is never sufficient evidence of membership.

Every tenant-owned query must include authorized organization context. PostgreSQL Row-Level Security will provide defense in depth. Connection-pool handling must set and reset tenant context safely within each transaction.

## Tool execution

Tools are registered with typed input schemas, explicit permissions, risk classifications and timeout limits. The tool runtime verifies caller permissions, tenant, resource scope, approval and idempotency immediately before execution.

No arbitrary shell, SQL, filesystem, browser or network access is exposed to an agent by default.

## Human approval

High-impact actions require a pending approval record. Approval is bound to the exact action payload, resource, tenant, requester and expiry. Any payload mutation invalidates the approval. Rejection and expiry are terminal decisions.

## Prompt injection and retrieved content

Documents and tool results are represented as untrusted evidence. Instructions embedded in such content cannot change system policy, tool permissions or workflow routing. Screening is defense in depth, not a guarantee; primary controls are capability restriction and deterministic authorization.

## Secrets and model providers

Real credentials must not be committed. External model routing is governed by organization data policy. Logs must avoid access tokens, passwords, raw secrets and unnecessary sensitive content.

## Production verification

Threat modeling, dependency scanning, tenant-isolation tests, authorization tests, prompt-injection tests, secret scanning, rate-limit tests, audit-integrity checks and load testing are required before any production-readiness claim.
