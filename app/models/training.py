"""Training path models."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.content import ContentScope, Course
    from app.models.organization import Brand
    from app.models.user import User


class TrainingPath(BaseModel):
    """Training path definition (e.g., 8-week new employee path)."""

    __tablename__ = "training_paths"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    scope_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("content_scopes.id"),
        nullable=False,
    )
    brand_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("brands.id"),
        index=True,
    )
    total_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="active")

    # Relationships
    stages: Mapped[List["TrainingStage"]] = relationship(
        "TrainingStage", back_populates="path", cascade="all, delete-orphan"
    )
    user_progress: Mapped[List["UserTrainingProgress"]] = relationship(
        "UserTrainingProgress", back_populates="path"
    )


class TrainingStage(BaseModel):
    """Training stage within a path."""

    __tablename__ = "training_stages"

    path_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("training_paths.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    week_start: Mapped[int] = mapped_column(Integer, nullable=False)
    week_end: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    path: Mapped["TrainingPath"] = relationship("TrainingPath", back_populates="stages")
    stage_courses: Mapped[List["StageCourse"]] = relationship(
        "StageCourse", back_populates="stage", cascade="all, delete-orphan"
    )


class StageCourse(BaseModel):
    """Association between stage and course."""

    __tablename__ = "stage_courses"

    stage_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("training_stages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id"),
        nullable=False,
    )
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    stage: Mapped["TrainingStage"] = relationship("TrainingStage", back_populates="stage_courses")


class UserTrainingProgress(BaseModel):
    """User's progress in a training path."""

    __tablename__ = "user_training_progress"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    path_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("training_paths.id"),
        nullable=False,
    )
    current_stage_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("training_stages.id"),
    )
    current_week: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress/completed/failed
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    path: Mapped["TrainingPath"] = relationship("TrainingPath", back_populates="user_progress")
