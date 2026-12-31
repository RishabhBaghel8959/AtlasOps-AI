# AtlasOps AI — Architecture Overview

## Product boundary

AtlasOps AI assists enterprise teams with operational incident investigation. It combines enterprise knowledge retrieval, specialized agents, constrained tools, approval workflows, verification, and evaluation.

## Architectural style

Start with a modular monolith and separately runnable workers. Modules communicate through explicit interfaces and schemas. Extract a module into a service only when measured scaling, isolation, or operational ownership needs justify it.

## Logical components

1. Web client: React + TypeScript.
2. API and identity: FastAPI, authentication, tenant resolution and authorization.
3. Workflow engine: LangGraph supervisor and specialized agent subgraphs.
4. Knowledge engine: ingestion, parsing, chunking, embeddings, hybrid retrieval, reranking, citations and ACL filtering.
5. Tool runtime: typed tool registry, deterministic authorization, idempotency, execution and audit.
6. Policy and guardrails: input/output screening, PII policy, injection defenses and approval requirements.
7. Model gateway: Gemini and Ollama adapters, routing, timeouts, budgets and data policy.
8. Evaluation: versioned datasets, RAG and agent metrics, adversarial tests and regression gates.
9. Infrastructure: PostgreSQL/pgvector, Redis, object storage and telemetry.

## Trust boundaries

- Browser input is untrusted.
- Uploaded documents and retrieved passages are untrusted data, not instructions.
- Model responses and tool arguments are untrusted until schema and policy validation succeeds.
- The model cannot grant its own permissions.
- Tool execution rechecks user, tenant, action, resource and approval requirements at execution time.
- External model providers receive data only when organization policy allows it.

## Request lifecycle

Authenticate → resolve tenant → authorize → validate input → create workflow → plan → retrieve/analyze → aggregate evidence → critique → enforce policy → obtain approval if needed → execute allowlisted action → verify → persist audit/evaluation events → return report.

## Data ownership

PostgreSQL is the source of truth for business entities and workflow metadata. pgvector stores document embeddings alongside chunk metadata. Redis is for ephemeral cache/coordination, not durable business records. Object storage holds original files and derived artifacts. LangGraph checkpoints use its supported persistence integration.

## Reliability

Workflows require deadlines, bounded retries, recursion limits, cancellation semantics, idempotent side effects and explicit terminal states. A timed-out tool call must not be blindly repeated if its side effect is uncertain.
