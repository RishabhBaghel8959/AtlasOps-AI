from sqlalchemy.orm import configure_mappers

from atlasops.db import models  # noqa: F401
from atlasops.db.base import Base


def test_expected_tables_are_registered() -> None:
    expected = {
        "organizations", "users", "roles", "permissions", "role_permissions",
        "memberships", "documents", "document_versions", "document_chunks",
        "incidents", "agent_runs", "agent_steps", "tool_executions",
        "approval_requests", "audit_logs",
    }
    assert expected.issubset(set(Base.metadata.tables))


def test_document_embedding_dimension_is_explicit() -> None:
    column = Base.metadata.tables["document_chunks"].c.embedding
    assert column.type.dim == 768


def test_orm_relationships_configure() -> None:
    configure_mappers()
