# ADR-003: Deterministic tool authorization

- Status: Accepted
- Date: 2026-12-31

## Context

Agents can propose tool calls, but natural-language model output is not a trustworthy authorization mechanism. Prompt-only restrictions can be bypassed or misinterpreted.

## Decision

A deterministic tool runtime enforces identity, tenant, resource scope, action permissions, risk policy, approval and idempotency immediately before any side effect.

## Consequences

- The model cannot elevate its own capabilities.
- Tool schemas and permissions are independently testable.
- Sensitive actions have explicit approval and audit records.
- Tool execution may be blocked even when an agent recommends it.
