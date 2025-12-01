"""Organization schemas (Company, Brand, Store)."""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import BaseSchema, IDSchema


# Brand schemas
class BrandBase(BaseModel):
    """Brand base schema."""

    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    logo_url: Optional[str] = None


class BrandCreate(BrandBase):
    """Brand creation schema."""

    company_id: UUID


class BrandUpdate(BaseModel):
    """Brand update schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None
    logo_url: Optional[str] = None
    status: Optional[str] = None


class BrandResponse(IDSchema):
    """Brand response schema."""

    name: str
    code: str
    description: Optional[str]
    logo_url: Optional[str]
    company_id: UUID
    status: str


# Store schemas
class StoreBase(BaseModel):
    """Store base schema."""

    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    address: Optional[str] = None
    phone: Optional[str] = None


class StoreCreate(StoreBase):
    """Store creation schema."""

    brand_id: UUID


class StoreUpdate(BaseModel):
    """Store update schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    address: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None


class StoreResponse(IDSchema):
    """Store response schema."""

    name: str
    code: str
    address: Optional[str]
    phone: Optional[str]
    brand_id: UUID
    status: str


class StoreWithBrandResponse(StoreResponse):
    """Store response with brand info."""

    brand_name: str
