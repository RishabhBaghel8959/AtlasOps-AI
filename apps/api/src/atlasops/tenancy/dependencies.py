"""Tenant context and permission dependencies."""
from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from atlasops.auth.dependencies import get_current_user
from atlasops.db.models.identity import Membership, Role, User
from atlasops.db.session import get_db


def get_current_membership(
    organization_header_id: UUID = Header(alias="X-Organization-ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Membership:
    """Resolve membership and set transaction-local PostgreSQL tenant context."""
    membership = db.scalar(
        select(Membership)
        .options(selectinload(Membership.role).selectinload(Role.permissions))
        .where(
            Membership.organization_id == organization_header_id,
            Membership.user_id == current_user.id,
        )
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization",
        )
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.current_organization', :organization_id, true)"),
            {"organization_id": str(organization_header_id)},
        )
    return membership


def require_permission(permission_code: str) -> Callable:
    """Build a dependency that requires one explicit organization permission."""

    def permission_dependency(
        membership: Membership = Depends(get_current_membership),
    ) -> Membership:
        granted = {permission.code for permission in membership.role.permissions}
        if permission_code not in granted:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return membership

    return permission_dependency
