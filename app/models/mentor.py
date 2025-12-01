"""Mentor assignment and evaluation models."""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.organization import Store


class MentorAssignment(BaseModel):
    """Mentor-Apprentice assignment."""

    __tablename__ = "mentor_assignments"

    mentor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    apprentice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id"),
        nullable=False,
        index=True,
    )
    assigned_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), default="active")  # active/completed/cancelled
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date)

    # Relationships
    evaluations: Mapped[List["MentorEvaluation"]] = relationship(
        "MentorEvaluation", back_populates="mentor_assignment", cascade="all, delete-orphan"
    )


class MentorEvaluation(BaseModel):
    """Three-dimension mentor evaluation."""

    __tablename__ = "mentor_evaluations"

    mentor_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("mentor_assignments.id"),
        nullable=False,
        index=True,
    )
    evaluator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    evaluation_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Three dimensions (0-100 each)
    skill_score: Mapped[Optional[int]] = mapped_column(Integer)  # 技能掌握 40%
    attitude_score: Mapped[Optional[int]] = mapped_column(Integer)  # 工作态度 30%
    teamwork_score: Mapped[Optional[int]] = mapped_column(Integer)  # 团队协作 30%

    weighted_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    comment: Mapped[Optional[str]] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("skill_score >= 0 AND skill_score <= 100"),
        CheckConstraint("attitude_score >= 0 AND attitude_score <= 100"),
        CheckConstraint("teamwork_score >= 0 AND teamwork_score <= 100"),
    )

    # Relationships
    mentor_assignment: Mapped["MentorAssignment"] = relationship(
        "MentorAssignment", back_populates="evaluations"
    )
