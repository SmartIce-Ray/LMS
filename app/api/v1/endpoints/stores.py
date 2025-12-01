"""Store management endpoints."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.models.organization import Brand, Store
from app.models.user import User
from app.schemas.organization import StoreCreate, StoreResponse, StoreUpdate, StoreWithBrandResponse
from app.schemas.common import PaginatedResponse, ResponseBase
from app.api.deps import get_current_user, require_roles

router = APIRouter()


@router.get("", response_model=PaginatedResponse[StoreWithBrandResponse])
async def list_stores(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    brand_id: UUID = Query(None),
    status_filter: str = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[StoreWithBrandResponse]:
    """List all stores with pagination."""
    query = (
        select(Store, Brand.name.label("brand_name"))
        .join(Brand, Store.brand_id == Brand.id)
        .where(Store.is_deleted == False)
    )

    if brand_id:
        query = query.where(Store.brand_id == brand_id)

    if status_filter:
        query = query.where(Store.status == status_filter)

    # Get total count
    count_query = select(func.count()).select_from(
        select(Store).where(Store.is_deleted == False).subquery()
    )
    if brand_id:
        count_query = select(func.count()).select_from(
            select(Store).where(
                Store.is_deleted == False,
                Store.brand_id == brand_id,
            ).subquery()
        )
    total = (await db.execute(count_query)).scalar() or 0

    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    rows = result.all()

    stores_data = []
    for store, brand_name in rows:
        store_dict = {
            "id": store.id,
            "name": store.name,
            "code": store.code,
            "address": store.address,
            "phone": store.phone,
            "brand_id": store.brand_id,
            "status": store.status,
            "brand_name": brand_name,
        }
        stores_data.append(StoreWithBrandResponse(**store_dict))

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=stores_data,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{store_id}", response_model=StoreWithBrandResponse)
async def get_store(
    store_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StoreWithBrandResponse:
    """Get store by ID."""
    result = await db.execute(
        select(Store, Brand.name.label("brand_name"))
        .join(Brand, Store.brand_id == Brand.id)
        .where(
            Store.id == store_id,
            Store.is_deleted == False,
        )
    )
    row = result.one_or_none()

    if not row:
        raise NotFoundException(detail="门店不存在")

    store, brand_name = row
    return StoreWithBrandResponse(
        id=store.id,
        name=store.name,
        code=store.code,
        address=store.address,
        phone=store.phone,
        brand_id=store.brand_id,
        status=store.status,
        brand_name=brand_name,
    )


@router.post("", response_model=StoreResponse, status_code=status.HTTP_201_CREATED)
async def create_store(
    request: StoreCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> StoreResponse:
    """Create a new store."""
    # Verify brand exists
    brand_result = await db.execute(
        select(Brand).where(
            Brand.id == request.brand_id,
            Brand.is_deleted == False,
        )
    )
    if not brand_result.scalar_one_or_none():
        raise NotFoundException(detail="品牌不存在")

    # Check if code already exists within brand
    result = await db.execute(
        select(Store).where(
            Store.code == request.code,
            Store.brand_id == request.brand_id,
            Store.is_deleted == False,
        )
    )
    if result.scalar_one_or_none():
        raise ConflictException(detail="门店编码已存在")

    store = Store(
        brand_id=request.brand_id,
        name=request.name,
        code=request.code,
        address=request.address,
        phone=request.phone,
        status="active",
    )

    db.add(store)
    await db.commit()
    await db.refresh(store)

    return StoreResponse.model_validate(store)


@router.put("/{store_id}", response_model=StoreResponse)
async def update_store(
    store_id: UUID,
    request: StoreUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin", "store_manager"])),
) -> StoreResponse:
    """Update a store."""
    result = await db.execute(
        select(Store).where(
            Store.id == store_id,
            Store.is_deleted == False,
        )
    )
    store = result.scalar_one_or_none()

    if not store:
        raise NotFoundException(detail="门店不存在")

    # Check code conflict if updating
    if request.code and request.code != store.code:
        code_check = await db.execute(
            select(Store).where(
                Store.code == request.code,
                Store.brand_id == store.brand_id,
                Store.id != store_id,
                Store.is_deleted == False,
            )
        )
        if code_check.scalar_one_or_none():
            raise ConflictException(detail="门店编码已存在")

    # Update fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(store, field, value)

    await db.commit()
    await db.refresh(store)

    return StoreResponse.model_validate(store)


@router.delete("/{store_id}", response_model=ResponseBase)
async def delete_store(
    store_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> ResponseBase:
    """Soft delete a store."""
    result = await db.execute(
        select(Store).where(
            Store.id == store_id,
            Store.is_deleted == False,
        )
    )
    store = result.scalar_one_or_none()

    if not store:
        raise NotFoundException(detail="门店不存在")

    store.is_deleted = True
    await db.commit()

    return ResponseBase(
        success=True,
        message="门店已删除",
    )
