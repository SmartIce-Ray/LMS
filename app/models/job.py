"""Job system models: JobLevel, JobCategory, Position."""

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import UserAssignment


class JobLevel(BaseModel):
    """Job level/rank definition."""

    __tablename__ = "job_levels"

    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    min_salary: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    max_salary: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2))
    min_tenure_months: Mapped[Optional[int]] = mapped_column(Integer)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    positions: Mapped[List["Position"]] = relationship(
        "Position",
        foreign_keys="Position.min_level_id",
        back_populates="min_level",
    )
    user_assignments: Mapped[List["UserAssignment"]] = relationship(
        "UserAssignment", back_populates="job_level"
    )


class JobCategory(BaseModel):
    """Job category (FOH/BOH)."""

    __tablename__ = "job_categories"

    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    positions: Mapped[List["Position"]] = relationship(
        "Position", back_populates="category"
    )


class Position(BaseModel):
    """Job position definition."""

    __tablename__ = "positions"

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_categories.id"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    min_level_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_levels.id"),
    )
    is_management: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    category: Mapped["JobCategory"] = relationship(
        "JobCategory", back_populates="positions"
    )
    min_level: Mapped[Optional["JobLevel"]] = relationship(
        "JobLevel",
        foreign_keys=[min_level_id],
        back_populates="positions",
    )
    user_assignments: Mapped[List["UserAssignment"]] = relationship(
        "UserAssignment", back_populates="position"
    )
