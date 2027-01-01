"""Seed tenant roles and enforce organization isolation with PostgreSQL RLS."""
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision = "0003_tenant_security"
down_revision = "0002_auth_sessions"
branch_labels = None
depends_on = None

ROLE_PERMISSIONS = {
    "owner": [
        "organization:read", "organization:manage", "members:read", "members:manage",
        "incidents:read", "incidents:write", "documents:read", "documents:write",
        "agents:read", "agents:execute", "approvals:read", "approvals:decide", "audit:read",
    ],
    "admin": [
        "organization:read", "organization:manage", "members:read", "members:manage",
        "incidents:read", "incidents:write", "documents:read", "documents:write",
        "agents:read", "agents:execute", "approvals:read", "approvals:decide", "audit:read",
    ],
    "operator": [
        "organization:read", "members:read", "incidents:read", "incidents:write",
        "documents:read", "documents:write", "agents:read", "agents:execute",
        "approvals:read",
    ],
    "viewer": [
        "organization:read", "members:read", "incidents:read", "documents:read",
        "agents:read", "approvals:read", "audit:read",
    ],
}

TENANT_TABLES = ("incidents", "documents", "agent_runs", "audit_logs")


def _create_rls(table: str, predicate: str) -> None:
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY tenant_isolation_{table} ON {table} "
        f"USING ({predicate}) WITH CHECK ({predicate})"
    )


def upgrade() -> None:
    now = datetime.now(UTC)
    roles = {
        name: uuid4()
        for name in ROLE_PERMISSIONS
    }
    permission_codes = sorted({code for codes in ROLE_PERMISSIONS.values() for code in codes})
    permissions = {code: uuid4() for code in permission_codes}

    role_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String(80)),
        sa.column("description", sa.String(500)),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    permission_table = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("code", sa.String(120)),
        sa.column("description", sa.String(500)),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    role_permissions = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )
    op.bulk_insert(
        role_table,
        [
            {
                "id": role_id,
                "name": name,
                "description": f"Built-in {name.title()} organization role",
                "created_at": now,
                "updated_at": now,
            }
            for name, role_id in roles.items()
        ],
    )
    op.bulk_insert(
        permission_table,
        [
            {
                "id": permission_id,
                "code": code,
                "description": code.replace(":", " ").replace("_", " ").title(),
                "created_at": now,
                "updated_at": now,
            }
            for code, permission_id in permissions.items()
        ],
    )
    op.bulk_insert(
        role_permissions,
        [
            {"role_id": roles[role_name], "permission_id": permissions[code]}
            for role_name, codes in ROLE_PERMISSIONS.items()
            for code in codes
        ],
    )

    # Membership lookup is bootstrapped from the authenticated user before an
    # organization context is selected. Once selected, the user can see that
    # organization's memberships as well.
    membership_policy = (
        "user_id = NULLIF(current_setting('app.current_user', true), '')::uuid "
        "OR organization_id = "
        "NULLIF(current_setting('app.current_organization', true), '')::uuid"
    )
    _create_rls("memberships", membership_policy)

    organization_predicate = (
        "organization_id = "
        "NULLIF(current_setting('app.current_organization', true), '')::uuid"
    )
    for table in TENANT_TABLES:
        _create_rls(table, organization_predicate)

    _create_rls(
        "document_versions",
        "EXISTS (SELECT 1 FROM documents d "
        "WHERE d.id = document_versions.document_id AND "
        "d.organization_id = NULLIF(current_setting('app.current_organization', true), '')::uuid)",
    )
    _create_rls(
        "document_chunks",
        "EXISTS (SELECT 1 FROM document_versions dv JOIN documents d "
        "ON d.id = dv.document_id WHERE dv.id = document_chunks.document_version_id AND "
        "d.organization_id = NULLIF(current_setting('app.current_organization', true), '')::uuid)",
    )
    _create_rls(
        "agent_steps",
        "EXISTS (SELECT 1 FROM agent_runs ar WHERE ar.id = agent_steps.agent_run_id AND "
        "ar.organization_id = NULLIF(current_setting('app.current_organization', true), '')::uuid)",
    )
    _create_rls(
        "tool_executions",
        "EXISTS (SELECT 1 FROM agent_steps ast JOIN agent_runs ar "
        "ON ar.id = ast.agent_run_id WHERE ast.id = tool_executions.agent_step_id AND "
        "ar.organization_id = NULLIF(current_setting('app.current_organization', true), '')::uuid)",
    )
    _create_rls(
        "approval_requests",
        "EXISTS (SELECT 1 FROM agent_runs ar WHERE ar.id = approval_requests.agent_run_id AND "
        "ar.organization_id = NULLIF(current_setting('app.current_organization', true), '')::uuid)",
    )


def downgrade() -> None:
    protected_tables = (
        "memberships", "incidents", "documents", "agent_runs", "audit_logs",
        "document_versions", "document_chunks", "agent_steps", "tool_executions",
        "approval_requests",
    )
    for table in protected_tables:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.execute(
        "DELETE FROM role_permissions WHERE role_id IN "
        "(SELECT id FROM roles WHERE name IN ('owner', 'admin', 'operator', 'viewer'))"
    )
    op.execute("DELETE FROM permissions WHERE code LIKE '%:%'")
    op.execute("DELETE FROM roles WHERE name IN ('owner', 'admin', 'operator', 'viewer')")
