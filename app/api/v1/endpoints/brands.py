"""Brand management endpoints."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.models.organization import Brand
from app.models.user import User
from app.schemas.organization import BrandCreate, BrandResponse, BrandUpdate
from app.schemas.common import PaginatedResponse, ResponseBase
from app.api.deps import get_current_user, require_roles

router = APIRouter()


@router.get("", response_model=PaginatedResponse[BrandResponse])
async def list_brands(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: str = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[BrandResponse]:
    """List all brands with pagination."""
    query = select(Brand).where(Brand.is_deleted == False)

    if status_filter:
        query = query.where(Brand.status == status_filter)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    brands = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[BrandResponse.model_validate(b) for b in brands],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{brand_id}", response_model=BrandResponse)
async def get_brand(
    brand_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BrandResponse:
    """Get brand by ID."""
    result = await db.execute(
        select(Brand).where(
            Brand.id == brand_id,
            Brand.is_deleted == False,
        )
    )
    brand = result.scalar_one_or_none()

    if not brand:
        raise NotFoundException(detail="品牌不存在")

    return BrandResponse.model_validate(brand)


@router.post("", response_model=BrandResponse, status_code=status.HTTP_201_CREATED)
async def create_brand(
    request: BrandCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin"])),
) -> BrandResponse:
    """Create a new brand (super_admin only)."""
    # Check if code already exists
    result = await db.execute(
        select(Brand).where(
            Brand.code == request.code,
            Brand.is_deleted == False,
        )
    )
    if result.scalar_one_or_none():
        raise ConflictException(detail="品牌编码已存在")

    brand = Brand(
        company_id=request.company_id,
        name=request.name,
        code=request.code,
        description=request.description,
        logo_url=request.logo_url,
        status="active",
    )

    db.add(brand)
    await db.commit()
    await db.refresh(brand)

    return BrandResponse.model_validate(brand)


@router.put("/{brand_id}", response_model=BrandResponse)
async def update_brand(
    brand_id: UUID,
    request: BrandUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> BrandResponse:
    """Update a brand."""
    result = await db.execute(
        select(Brand).where(
            Brand.id == brand_id,
            Brand.is_deleted == False,
        )
    )
    brand = result.scalar_one_or_none()

    if not brand:
        raise NotFoundException(detail="品牌不存在")

    # Check code conflict if updating
    if request.code and request.code != brand.code:
        code_check = await db.execute(
            select(Brand).where(
                Brand.code == request.code,
                Brand.id != brand_id,
                Brand.is_deleted == False,
            )
        )
        if code_check.scalar_one_or_none():
            raise ConflictException(detail="品牌编码已存在")

    # Update fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(brand, field, value)

    await db.commit()
    await db.refresh(brand)

    return BrandResponse.model_validate(brand)


@router.delete("/{brand_id}", response_model=ResponseBase)
async def delete_brand(
    brand_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin"])),
) -> ResponseBase:
    """Soft delete a brand (super_admin only)."""
    result = await db.execute(
        select(Brand).where(
            Brand.id == brand_id,
            Brand.is_deleted == False,
        )
    )
    brand = result.scalar_one_or_none()

    if not brand:
        raise NotFoundException(detail="品牌不存在")

    brand.is_deleted = True
    await db.commit()

    return ResponseBase(
        success=True,
        message="品牌已删除",
    )
