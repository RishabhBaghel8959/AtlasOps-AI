"""Organization membership and RBAC API tests using SQLite."""
from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from atlasops.auth.security import create_access_token, hash_password
from atlasops.db.models.auth import AuthSession
from atlasops.db.models.identity import (
    Membership,
    Organization,
    Permission,
    Role,
    User,
    role_permissions,
)
from atlasops.db.session import get_db
from atlasops.main import app


@pytest.fixture
def tenancy_context() -> Iterator[dict[str, object]]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    for table in (
        User.__table__,
        AuthSession.__table__,
        Organization.__table__,
        Role.__table__,
        Permission.__table__,
        role_permissions,
        Membership.__table__,
    ):
        table.create(engine)

    factory = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)
    db = factory()
    owner = User(email="owner@example.com", password_hash=hash_password("Owner-password-123"))
    viewer = User(email="viewer@example.com", password_hash=hash_password("Viewer-password-123"))
    outsider = User(email="outsider@example.com", password_hash=hash_password("Outsider-password-123"))
    owner_role = Role(name="owner", description="Owner")
    viewer_role = Role(name="viewer", description="Viewer")
    operator_role = Role(name="operator", description="Operator")
    permissions = [
        Permission(code="members:read"),
        Permission(code="members:manage"),
    ]
    owner_role.permissions = permissions
    viewer_role.permissions = [permissions[0]]
    organization = Organization(name="Test Organization", slug="test-organization")
    db.add_all([owner, viewer, outsider, owner_role, viewer_role, operator_role, organization])
    db.flush()
    db.add_all(
        [
            Membership(organization_id=organization.id, user_id=owner.id, role_id=owner_role.id),
            Membership(organization_id=organization.id, user_id=viewer.id, role_id=viewer_role.id),
        ]
    )
    db.commit()

    def override_get_db() -> Iterator[Session]:
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    context: dict[str, object] = {
        "client": TestClient(app),
        "organization_id": organization.id,
        "owner_token": create_access_token(owner.id),
        "viewer_token": create_access_token(viewer.id),
        "outsider_token": create_access_token(outsider.id),
    }
    try:
        yield context
    finally:
        context["client"].close()
        app.dependency_overrides.clear()
        db.close()
        engine.dispose()


def _headers(token: str, organization_id: UUID) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "X-Organization-ID": str(organization_id),
    }


def test_owner_can_list_and_add_organization_members(tenancy_context: dict[str, object]) -> None:
    client = tenancy_context["client"]
    organization_id = tenancy_context["organization_id"]
    headers = _headers(tenancy_context["owner_token"], organization_id)

    listed = client.get("/api/v1/organizations", headers=headers)
    assert listed.status_code == 200
    assert [item["slug"] for item in listed.json()] == ["test-organization"]

    added = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers=headers,
        json={"email": "outsider@example.com", "role": "operator"},
    )
    assert added.status_code == 201
    assert added.json()["role"] == "operator"


def test_viewer_cannot_manage_members(tenancy_context: dict[str, object]) -> None:
    client = tenancy_context["client"]
    organization_id = tenancy_context["organization_id"]
    response = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers=_headers(tenancy_context["viewer_token"], organization_id),
        json={"email": "outsider@example.com", "role": "operator"},
    )
    assert response.status_code == 403


def test_non_member_cannot_read_organization_members(
    tenancy_context: dict[str, object],
) -> None:
    client = tenancy_context["client"]
    organization_id = tenancy_context["organization_id"]
    response = client.get(
        f"/api/v1/organizations/{organization_id}/members",
        headers=_headers(tenancy_context["outsider_token"], organization_id),
    )
    assert response.status_code == 403


def test_duplicate_membership_is_rejected(tenancy_context: dict[str, object]) -> None:
    client = tenancy_context["client"]
    organization_id = tenancy_context["organization_id"]
    response = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers=_headers(tenancy_context["owner_token"], organization_id),
        json={"email": "viewer@example.com", "role": "operator"},
    )
    assert response.status_code == 409
