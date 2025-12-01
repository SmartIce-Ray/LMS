"""Practical exam models."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.content import Course
    from app.models.learning import Enrollment
    from app.models.user import User


class PracticalExamTemplate(BaseModel):
    """Practical exam template with checklist items."""

    __tablename__ = "practical_exam_templates"

    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    passing_score: Mapped[int] = mapped_column(Integer, default=60)

    # Relationships
    items: Mapped[List["PracticalExamItem"]] = relationship(
        "PracticalExamItem", back_populates="template", cascade="all, delete-orphan"
    )
    records: Mapped[List["PracticalExamRecord"]] = relationship(
        "PracticalExamRecord", back_populates="template"
    )


class PracticalExamItem(BaseModel):
    """Checklist item for practical exam."""

    __tablename__ = "practical_exam_items"

    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practical_exam_templates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_text: Mapped[str] = mapped_column(String(500), nullable=False)
    max_score: Mapped[int] = mapped_column(Integer, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    template: Mapped["PracticalExamTemplate"] = relationship(
        "PracticalExamTemplate", back_populates="items"
    )
    scores: Mapped[List["PracticalExamScore"]] = relationship(
        "PracticalExamScore", back_populates="item"
    )


class PracticalExamRecord(BaseModel):
    """Practical exam attempt record."""

    __tablename__ = "practical_exam_records"

    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enrollments.id"),
        nullable=False,
        index=True,
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practical_exam_templates.id"),
        nullable=False,
    )
    evaluator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )
    total_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    is_passed: Mapped[Optional[bool]] = mapped_column(Boolean)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    template: Mapped["PracticalExamTemplate"] = relationship(
        "PracticalExamTemplate", back_populates="records"
    )
    scores: Mapped[List["PracticalExamScore"]] = relationship(
        "PracticalExamScore", back_populates="record", cascade="all, delete-orphan"
    )


class PracticalExamScore(BaseModel):
    """Score for each checklist item."""

    __tablename__ = "practical_exam_scores"

    record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practical_exam_records.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("practical_exam_items.id"),
        nullable=False,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    record: Mapped["PracticalExamRecord"] = relationship(
        "PracticalExamRecord", back_populates="scores"
    )
    item: Mapped["PracticalExamItem"] = relationship(
        "PracticalExamItem", back_populates="scores"
    )
