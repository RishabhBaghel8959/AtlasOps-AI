"""Organization and membership API schemas."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    status: str
    created_at: datetime


class MemberCreate(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    role: Literal["admin", "operator", "viewer"]


class MemberRoleUpdate(BaseModel):
    role: Literal["admin", "operator", "viewer"]


class MemberRead(BaseModel):
    user_id: UUID
    email: str
    full_name: str | None
    role: str
    joined_at: datetime
