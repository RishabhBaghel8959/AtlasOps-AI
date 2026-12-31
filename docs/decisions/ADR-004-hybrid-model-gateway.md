# ADR-004: Hybrid model gateway

- Status: Accepted
- Date: 2026-12-31

## Context

The platform needs both hosted reasoning capability and local inference options. Organizations may have different privacy, latency, availability and cost constraints.

## Decision

Expose provider-neutral model interfaces and adapters for Gemini and Ollama. Route requests using task requirements and organization data policy. Provider choice is not made directly by agents.

## Consequences

- Agents remain independent of provider-specific SDKs.
- Local-only policy can prevent external transmission.
- Model routing, fallback, timeouts and cost budgets are centralized.
- Each adapter needs contract tests and model-specific evaluation.
