"""Common Pydantic schemas."""

from enum import Enum
from typing import Any, Generic, List, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class StatusEnum(str, Enum):
    """Status enumeration."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    PENDING = "pending"


class ResponseBase(BaseModel):
    """Base response schema."""

    success: bool = True
    message: str = "Success"
    data: Optional[Any] = None


DataT = TypeVar("DataT")


class PaginatedResponse(BaseModel, Generic[DataT]):
    """Paginated response schema."""

    success: bool = True
    message: str = "Success"
    data: List[DataT]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginationParams(BaseModel):
    """Pagination parameters."""

    page: int = 1
    page_size: int = 20

    @property
    def skip(self) -> int:
        """Calculate skip offset."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Return page size as limit."""
        return self.page_size


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(from_attributes=True)


class IDSchema(BaseSchema):
    """Schema with UUID ID."""

    id: UUID
