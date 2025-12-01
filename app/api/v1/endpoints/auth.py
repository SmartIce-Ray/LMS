"""Authentication endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
    UnauthorizedException,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.models.notification import UserRegistration
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    Token,
    UserResponse,
)
from app.schemas.common import ResponseBase
from app.api.deps import get_current_user

router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> Token:
    """User login endpoint."""
    # Find user by username
    result = await db.execute(
        select(User).where(
            User.username == request.username,
            User.is_deleted == False,
        )
    )
    user = result.scalar_one_or_none()

    if not user:
        raise UnauthorizedException(detail="用户名或密码错误")

    if not verify_password(request.password, user.password_hash):
        raise UnauthorizedException(detail="用户名或密码错误")

    if user.status != "active":
        raise UnauthorizedException(detail="账号已被禁用")

    # Create tokens
    access_token = create_access_token(subject=str(user.id))
    refresh_token = create_refresh_token(subject=str(user.id))

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/register", response_model=ResponseBase, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> ResponseBase:
    """User self-registration endpoint (requires approval)."""
    # Check if username already exists
    result = await db.execute(
        select(User).where(User.username == request.username)
    )
    if result.scalar_one_or_none():
        raise ConflictException(detail="用户名已存在")

    # Create registration request
    registration = UserRegistration(
        username=request.username,
        password_hash=get_password_hash(request.password),
        name=request.name,
        phone=request.phone,
        store_id=request.store_id,
        position_id=request.position_id,
        status="pending",
    )

    db.add(registration)
    await db.commit()

    return ResponseBase(
        success=True,
        message="注册申请已提交，请等待审核",
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> Token:
    """Refresh access token using refresh token."""
    payload = verify_token(request.refresh_token, token_type="refresh")

    if not payload:
        raise UnauthorizedException(detail="无效的刷新令牌")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException(detail="无效的令牌")

    # Verify user still exists and is active
    result = await db.execute(
        select(User).where(
            User.id == UUID(user_id),
            User.is_deleted == False,
        )
    )
    user = result.scalar_one_or_none()

    if not user or user.status != "active":
        raise UnauthorizedException(detail="用户不存在或已被禁用")

    # Create new tokens
    access_token = create_access_token(subject=str(user.id))
    new_refresh_token = create_refresh_token(subject=str(user.id))

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Get current user information."""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        name=current_user.name,
        phone=current_user.phone,
        email=current_user.email,
        status=current_user.status,
    )


@router.post("/change-password", response_model=ResponseBase)
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ResponseBase:
    """Change current user's password."""
    if not verify_password(request.old_password, current_user.password_hash):
        raise BadRequestException(detail="原密码错误")

    current_user.password_hash = get_password_hash(request.new_password)
    await db.commit()

    return ResponseBase(
        success=True,
        message="密码修改成功",
    )
