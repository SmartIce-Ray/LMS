"""User schemas."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import BaseSchema, IDSchema


class UserBase(BaseModel):
    """User base schema."""

    username: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=1, max_length=50)
    phone: Optional[str] = Field(None, min_length=10, max_length=20)
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = None


class UserCreate(UserBase):
    """User creation schema."""

    password: str = Field(..., min_length=6)
    store_id: UUID
    position_id: UUID


class UserUpdate(BaseModel):
    """User update schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, min_length=10, max_length=20)
    email: Optional[EmailStr] = None
    avatar_url: Optional[str] = None
    status: Optional[str] = None


class UserResponse(IDSchema):
    """User response schema."""

    username: str
    name: str
    phone: Optional[str]
    email: Optional[str]
    avatar_url: Optional[str]
    status: str
    created_at: datetime


class UserDetailResponse(UserResponse):
    """User detail response with position and store info."""

    store_id: Optional[UUID]
    store_name: Optional[str]
    position_id: Optional[UUID]
    position_name: Optional[str]
    job_level: Optional[str]
    roles: List[str] = []


class UserAssignmentCreate(BaseModel):
    """User assignment creation schema."""

    user_id: UUID
    store_id: UUID
    position_id: UUID
    is_primary: bool = True


class UserAssignmentResponse(IDSchema):
    """User assignment response schema."""

    user_id: UUID
    store_id: UUID
    store_name: str
    position_id: UUID
    position_name: str
    is_primary: bool
    start_date: datetime
    end_date: Optional[datetime]


class UserRoleAssign(BaseModel):
    """User role assignment schema."""

    user_id: UUID
    role_ids: List[UUID]


# Registration approval schemas
class RegistrationResponse(IDSchema):
    """Registration response schema."""

    username: str
    name: str
    phone: str
    store_id: UUID
    store_name: Optional[str]
    position_id: UUID
    position_name: Optional[str]
    status: str
    created_at: datetime


class RegistrationApproval(BaseModel):
    """Registration approval schema."""

    approved: bool
    rejection_reason: Optional[str] = None
