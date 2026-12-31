# ADR-002: PostgreSQL and pgvector

- Status: Accepted
- Date: 2026-12-31

## Context

The platform needs relational integrity for organizations, memberships, incidents, approvals, workflows and audit events, alongside vector similarity search for document chunks.

## Decision

Use PostgreSQL as the system of record and pgvector for vector storage/search. Use object storage for original files and Redis for ephemeral caching/coordination.

## Consequences

- Fewer stateful systems to operate initially.
- Tenant-aware relational constraints and transactions.
- Vector index choice and embedding dimensions must be validated against the selected embedding model and corpus before production.
- Retrieval performance must be benchmarked; this decision does not assume pgvector is optimal at every scale.
