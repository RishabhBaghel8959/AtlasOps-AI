# AtlasOps AI

Enterprise Agentic Intelligence & Operations Platform.

AtlasOps AI investigates enterprise operational incidents using controlled multi-agent workflows, enterprise knowledge retrieval, policy-enforced tools, human approvals, verification, and measurable evaluation.

## Project status

**Stage:** Foundation / Phase 1  
**Architecture:** Modular monolith with separately runnable workers  
**Backend:** FastAPI, Python 3.12, SQLAlchemy 2.x, Alembic  
**AI orchestration:** LangGraph  
**Storage:** PostgreSQL + pgvector, Redis, S3-compatible object storage  
**Models:** Gemini and Ollama through provider adapters

> Features are marked complete only after implementation and tests exist.

## Engineering principles

- Tenant isolation is enforced by application authorization and database controls.
- LLM output is untrusted input. Deterministic policy code authorizes every tool operation.
- Sensitive actions require explicit approval and auditable execution.
- AI quality is measured with versioned datasets and reproducible evaluation runs.
- Production readiness requires security, reliability, and performance evidence.

## Documentation

- Architecture overview: `docs/architecture/overview.md`
- Architecture decisions: `docs/decisions/README.md`
- Security model: `docs/security/security-model.md`
- Development guide: `docs/development.md`
