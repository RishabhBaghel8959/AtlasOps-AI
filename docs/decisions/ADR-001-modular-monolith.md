# ADR-001: Modular monolith first

- Status: Accepted
- Date: 2026-12-31

## Context

The product spans API, identity, workflows, RAG, tool execution, evaluation and observability. Splitting all components into microservices at the outset would introduce deployment, networking and distributed-transaction complexity before independent scaling needs are known.

## Decision

Use a modular monolith for the API and domain modules, with separately runnable worker processes for long-running ingestion, agent workflows and evaluation. Define explicit module interfaces and schemas.

## Consequences

- Easier local development and integration testing.
- Clear module boundaries without premature service operations.
- Workers can scale independently.
- Service extraction remains possible when justified by measured load or ownership boundaries.
