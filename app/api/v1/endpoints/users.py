"""User management endpoints."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.core.security import get_password_hash
from app.models.organization import Store
from app.models.job import Position
from app.models.user import User, UserAssignment, UserRole, Role
from app.models.notification import UserRegistration
from app.schemas.user import (
    UserCreate,
    UserDetailResponse,
    UserResponse,
    UserUpdate,
    UserAssignmentCreate,
    UserAssignmentResponse,
    UserRoleAssign,
    RegistrationResponse,
    RegistrationApproval,
)
from app.schemas.common import PaginatedResponse, ResponseBase
from app.api.deps import get_current_user, require_roles

router = APIRouter()


@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    store_id: UUID = Query(None),
    status_filter: str = Query(None, alias="status"),
    search: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[UserResponse]:
    """List users with pagination."""
    query = select(User).where(User.is_deleted == False)

    if status_filter:
        query = query.where(User.status == status_filter)

    if search:
        query = query.where(
            (User.username.ilike(f"%{search}%")) |
            (User.name.ilike(f"%{search}%"))
        )

    # Filter by store through assignments
    if store_id:
        query = query.join(UserAssignment).where(
            UserAssignment.store_id == store_id,
            UserAssignment.is_primary == True,
        )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    users = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{user_id}", response_model=UserDetailResponse)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserDetailResponse:
    """Get user by ID with details."""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.is_deleted == False,
        )
    )
    user = result.scalar_one_or_none()

    if not user:
        raise NotFoundException(detail="用户不存在")

    # Get primary assignment
    assignment_result = await db.execute(
        select(UserAssignment, Store, Position)
        .join(Store, UserAssignment.store_id == Store.id)
        .join(Position, UserAssignment.position_id == Position.id)
        .where(
            UserAssignment.user_id == user_id,
            UserAssignment.is_primary == True,
        )
    )
    assignment_row = assignment_result.one_or_none()

    store_id = store_name = position_id = position_name = job_level = None
    if assignment_row:
        assignment, store, position = assignment_row
        store_id = store.id
        store_name = store.name
        position_id = position.id
        position_name = position.name
        job_level = position.job_level_id

    # Get user roles
    roles_result = await db.execute(
        select(Role.name)
        .join(UserRole, Role.id == UserRole.role_id)
        .where(UserRole.user_id == user_id)
    )
    roles = [r[0] for r in roles_result.all()]

    return UserDetailResponse(
        id=user.id,
        username=user.username,
        name=user.name,
        phone=user.phone,
        email=user.email,
        avatar_url=user.avatar_url,
        status=user.status,
        created_at=user.created_at,
        store_id=store_id,
        store_name=store_name,
        position_id=position_id,
        position_name=position_name,
        job_level=str(job_level) if job_level else None,
        roles=roles,
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    request: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin", "store_manager"])),
) -> UserResponse:
    """Create a new user (admin only)."""
    # Check username conflict
    result = await db.execute(
        select(User).where(User.username == request.username)
    )
    if result.scalar_one_or_none():
        raise ConflictException(detail="用户名已存在")

    # Verify store and position exist
    store_result = await db.execute(
        select(Store).where(Store.id == request.store_id, Store.is_deleted == False)
    )
    if not store_result.scalar_one_or_none():
        raise NotFoundException(detail="门店不存在")

    position_result = await db.execute(
        select(Position).where(Position.id == request.position_id)
    )
    if not position_result.scalar_one_or_none():
        raise NotFoundException(detail="岗位不存在")

    # Create user
    user = User(
        username=request.username,
        password_hash=get_password_hash(request.password),
        name=request.name,
        phone=request.phone,
        email=request.email,
        avatar_url=request.avatar_url,
        status="active",
    )

    db.add(user)
    await db.flush()

    # Create primary assignment
    assignment = UserAssignment(
        user_id=user.id,
        store_id=request.store_id,
        position_id=request.position_id,
        is_primary=True,
    )
    db.add(assignment)

    await db.commit()
    await db.refresh(user)

    return UserResponse.model_validate(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    request: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Update user (self or admin)."""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.is_deleted == False,
        )
    )
    user = result.scalar_one_or_none()

    if not user:
        raise NotFoundException(detail="用户不存在")

    # Update fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    await db.commit()
    await db.refresh(user)

    return UserResponse.model_validate(user)


@router.delete("/{user_id}", response_model=ResponseBase)
async def delete_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin", "store_manager"])),
) -> ResponseBase:
    """Soft delete user (archive)."""
    result = await db.execute(
        select(User).where(
            User.id == user_id,
            User.is_deleted == False,
        )
    )
    user = result.scalar_one_or_none()

    if not user:
        raise NotFoundException(detail="用户不存在")

    # Archive instead of delete
    user.status = "archived"
    user.is_deleted = True
    await db.commit()

    return ResponseBase(
        success=True,
        message="用户已归档",
    )


# Registration approval endpoints
@router.get("/registrations/pending", response_model=PaginatedResponse[RegistrationResponse])
async def list_pending_registrations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    store_id: UUID = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin", "store_manager"])),
) -> PaginatedResponse[RegistrationResponse]:
    """List pending registration requests."""
    query = select(UserRegistration).where(UserRegistration.status == "pending")

    if store_id:
        query = query.where(UserRegistration.store_id == store_id)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    registrations = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[RegistrationResponse.model_validate(r) for r in registrations],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/registrations/{registration_id}/approve", response_model=ResponseBase)
async def approve_registration(
    registration_id: UUID,
    request: RegistrationApproval,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin", "store_manager"])),
) -> ResponseBase:
    """Approve or reject a registration request."""
    result = await db.execute(
        select(UserRegistration).where(
            UserRegistration.id == registration_id,
            UserRegistration.status == "pending",
        )
    )
    registration = result.scalar_one_or_none()

    if not registration:
        raise NotFoundException(detail="注册申请不存在")

    if request.approved:
        # Create user from registration
        user = User(
            username=registration.username,
            password_hash=registration.password_hash,
            name=registration.name,
            phone=registration.phone,
            status="active",
        )
        db.add(user)
        await db.flush()

        # Create assignment
        assignment = UserAssignment(
            user_id=user.id,
            store_id=registration.store_id,
            position_id=registration.position_id,
            is_primary=True,
        )
        db.add(assignment)

        registration.status = "approved"
        registration.approved_by = current_user.id
        message = "注册申请已批准"
    else:
        registration.status = "rejected"
        registration.rejection_reason = request.rejection_reason
        message = "注册申请已拒绝"

    await db.commit()

    return ResponseBase(
        success=True,
        message=message,
    )


# Role assignment endpoints
@router.post("/{user_id}/roles", response_model=ResponseBase)
async def assign_roles(
    user_id: UUID,
    role_ids: List[UUID],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> ResponseBase:
    """Assign roles to a user."""
    # Verify user exists
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_deleted == False)
    )
    if not result.scalar_one_or_none():
        raise NotFoundException(detail="用户不存在")

    # Remove existing roles
    await db.execute(
        UserRole.__table__.delete().where(UserRole.user_id == user_id)
    )

    # Add new roles
    for role_id in role_ids:
        role_result = await db.execute(
            select(Role).where(Role.id == role_id)
        )
        if not role_result.scalar_one_or_none():
            raise NotFoundException(detail=f"角色 {role_id} 不存在")

        user_role = UserRole(user_id=user_id, role_id=role_id)
        db.add(user_role)

    await db.commit()

    return ResponseBase(
        success=True,
        message="角色分配成功",
    )
