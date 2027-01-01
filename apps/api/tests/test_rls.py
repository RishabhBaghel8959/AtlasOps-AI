"""PostgreSQL integration tests for tenant row-level security."""
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

DATABASE_URL = os.getenv("ATLASOPS_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="ATLASOPS_TEST_DATABASE_URL is required for PostgreSQL RLS integration tests",
)


def test_rls_isolates_incident_reads_and_blocks_cross_tenant_writes() -> None:
    engine = create_engine(DATABASE_URL)
    organization_a = uuid4()
    organization_b = uuid4()
    incident_a = uuid4()
    incident_b = uuid4()

    try:
        with engine.connect() as connection:
            bypasses_rls = connection.execute(
                text(
                    "SELECT rolsuper OR rolbypassrls FROM pg_roles "
                    "WHERE rolname = current_user"
                )
            ).scalar_one()
            assert not bypasses_rls, (
                "RLS integration tests must connect as a non-superuser without BYPASSRLS"
            )

        with engine.begin() as connection:
            for organization_id, slug in (
                (organization_a, f"rls-a-{organization_a.hex}"),
                (organization_b, f"rls-b-{organization_b.hex}"),
            ):
                connection.execute(
                    text(
                        "INSERT INTO organizations "
                        "(id, name, slug, status, created_at, updated_at) "
                        "VALUES (:id, :name, :slug, 'active', now(), now())"
                    ),
                    {"id": organization_id, "name": slug, "slug": slug},
                )

            for organization_id, incident_id in (
                (organization_a, incident_a),
                (organization_b, incident_b),
            ):
                connection.execute(
                    text("SELECT set_config('app.current_organization', :org, true)"),
                    {"org": str(organization_id)},
                )
                connection.execute(
                    text(
                        "INSERT INTO incidents "
                        "(id, organization_id, title, description, severity, status, "
                        "created_at, updated_at) "
                        "VALUES (:id, :org, 'RLS test', 'test record', 'low', 'open', now(), now())"
                    ),
                    {"id": incident_id, "org": organization_id},
                )

            connection.execute(
                text("SELECT set_config('app.current_organization', :org, true)"),
                {"org": str(organization_a)},
            )
            visible_a = connection.execute(text("SELECT id FROM incidents")).scalars().all()
            assert visible_a == [incident_a]

            connection.execute(
                text("SELECT set_config('app.current_organization', :org, true)"),
                {"org": str(organization_b)},
            )
            visible_b = connection.execute(text("SELECT id FROM incidents")).scalars().all()
            assert visible_b == [incident_b]

            connection.execute(text("SELECT set_config('app.current_organization', '', true)"))
            assert connection.execute(text("SELECT id FROM incidents")).scalars().all() == []

            connection.execute(
                text("SELECT set_config('app.current_organization', :org, true)"),
                {"org": str(organization_a)},
            )
            with pytest.raises(DBAPIError):
                with connection.begin_nested():
                    connection.execute(
                        text(
                            "INSERT INTO incidents "
                            "(id, organization_id, title, description, severity, status, "
                            "created_at, updated_at) "
                            "VALUES (:id, :org, 'Forbidden', 'cross tenant', 'low', 'open', now(), now())"
                        ),
                        {"id": uuid4(), "org": organization_b},
                    )
    finally:
        engine.dispose()
