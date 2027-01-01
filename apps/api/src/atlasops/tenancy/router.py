"""Organization lifecycle and member administration endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from atlasops.auth.dependencies import get_current_user
from atlasops.db.models.identity import Membership, Organization, Role, User
from atlasops.db.session import get_db
from atlasops.tenancy.dependencies import require_permission
from atlasops.tenancy.schemas import (
    MemberCreate,
    MemberRead,
    MemberRoleUpdate,
    OrganizationCreate,
    OrganizationRead,
)

router = APIRouter(prefix="/organizations", tags=["organizations"])
require_member_read = require_permission("members:read")
require_member_manage = require_permission("members:manage")


def _member_read(membership: Membership) -> MemberRead:
    return MemberRead(
        user_id=membership.user.id,
        email=membership.user.email,
        full_name=membership.user.full_name,
        role=membership.role.name,
        joined_at=membership.created_at,
    )


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    """Create an organization and make the creator its owner."""
    organization = Organization(name=payload.name.strip(), slug=payload.slug)
    owner_role = db.scalar(select(Role).where(Role.name == "owner"))
    if owner_role is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Organization roles have not been initialized; apply database migrations",
        )
    db.add(organization)
    try:
        db.flush()
        db.add(
            Membership(
                organization_id=organization.id,
                user_id=current_user.id,
                role_id=owner_role.id,
            )
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this slug already exists",
        ) from None
    db.refresh(organization)
    return organization


@router.get("", response_model=list[OrganizationRead])
def list_organizations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Organization]:
    """List only organizations the authenticated user belongs to."""
    return list(
        db.scalars(
            select(Organization)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(Membership.user_id == current_user.id)
            .order_by(Organization.name)
            .limit(limit)
            .offset(offset)
        ).all()
    )


@router.get("/{organization_id}/members", response_model=list[MemberRead])
def list_members(
    organization_id: UUID,
    membership: Membership = Depends(require_member_read),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[MemberRead]:
    """List members within the selected organization."""
    if membership.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Organization context does not match the URL")
    rows = db.scalars(
        select(Membership)
        .where(Membership.organization_id == organization_id)
        .order_by(Membership.created_at)
        .limit(limit)
        .offset(offset)
    ).all()
    return [_member_read(row) for row in rows]


@router.post(
    "/{organization_id}/members",
    response_model=MemberRead,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    organization_id: UUID,
    payload: MemberCreate,
    membership: Membership = Depends(require_member_manage),
    db: Session = Depends(get_db),
) -> MemberRead:
    """Add an existing AtlasOps account with a non-owner organization role."""
    if membership.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Organization context does not match the URL")
    if membership.role.name != "owner" and payload.role == "admin":
        raise HTTPException(status_code=403, detail="Only an owner can grant the admin role")

    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is None:
        raise HTTPException(status_code=404, detail="User account not found")
    existing = db.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="User is already an organization member")
    role = db.scalar(select(Role).where(Role.name == payload.role))
    if role is None:
        raise HTTPException(status_code=503, detail="Organization roles are not initialized")

    new_membership = Membership(
        organization_id=organization_id,
        user_id=user.id,
        role_id=role.id,
    )
    db.add(new_membership)
    db.commit()
    db.refresh(new_membership)
    return _member_read(new_membership)


@router.patch("/{organization_id}/members/{user_id}/role", response_model=MemberRead)
def update_member_role(
    organization_id: UUID,
    user_id: UUID,
    payload: MemberRoleUpdate,
    membership: Membership = Depends(require_member_manage),
    db: Session = Depends(get_db),
) -> MemberRead:
    """Change a member's role without allowing owner-role assignment or demotion."""
    if membership.organization_id != organization_id:
        raise HTTPException(status_code=403, detail="Organization context does not match the URL")
    target = db.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == user_id,
        )
    )
    if target is None:
        raise HTTPException(status_code=404, detail="Organization member not found")
    if target.role.name == "owner":
        raise HTTPException(status_code=403, detail="The owner role cannot be changed here")
    if membership.role.name != "owner" and (
        payload.role == "admin" or target.role.name == "admin"
    ):
        raise HTTPException(status_code=403, detail="Only an owner can manage the Admin role")

    role = db.scalar(select(Role).where(Role.name == payload.role))
    if role is None:
        raise HTTPException(status_code=503, detail="Organization roles are not initialized")
    target.role_id = role.id
    db.commit()
    db.refresh(target)
    return _member_read(target)
