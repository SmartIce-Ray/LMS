"""Organization models: Company, Brand, Store."""

import uuid
from datetime import date
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Date, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, SoftDeleteMixin

if TYPE_CHECKING:
    from app.models.user import User, UserAssignment


class Company(BaseModel, SoftDeleteMixin):
    """Enterprise/Company entity."""

    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    legal_name: Mapped[Optional[str]] = mapped_column(String(200))
    unified_code: Mapped[Optional[str]] = mapped_column(String(50))  # Social credit code

    # Relationships
    brands: Mapped[List["Brand"]] = relationship(
        "Brand", back_populates="company", cascade="all, delete-orphan"
    )


class Brand(BaseModel, SoftDeleteMixin):
    """Brand entity under a company."""

    __tablename__ = "brands"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500))

    # Relationships
    company: Mapped["Company"] = relationship("Company", back_populates="brands")
    stores: Mapped[List["Store"]] = relationship(
        "Store", back_populates="brand", cascade="all, delete-orphan"
    )


class Store(BaseModel, SoftDeleteMixin):
    """Store entity under a brand."""

    __tablename__ = "stores"

    brand_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("brands.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(String(500))
    city: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    district: Mapped[Optional[str]] = mapped_column(String(50))
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    opening_date: Mapped[Optional[date]] = mapped_column(Date)

    # Relationships
    brand: Mapped["Brand"] = relationship("Brand", back_populates="stores")
    user_assignments: Mapped[List["UserAssignment"]] = relationship(
        "UserAssignment", back_populates="store"
    )
