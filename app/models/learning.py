"""Learning progress models: Enrollment, LearningProgress."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.content import Course, Content
    from app.models.exam import ExamAttempt


class Enrollment(BaseModel):
    """Course enrollment entity."""

    __tablename__ = "enrollments"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id"),
        nullable=False,
        index=True,
    )
    assigned_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
    )
    enrollment_type: Mapped[str] = mapped_column(String(20), nullable=False)  # auto/manual/self
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="enrolled", index=True)  # enrolled/in_progress/completed/expired
    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    course: Mapped["Course"] = relationship("Course", back_populates="enrollments")
    learning_progress: Mapped[List["LearningProgress"]] = relationship(
        "LearningProgress", back_populates="enrollment", cascade="all, delete-orphan"
    )
    exam_attempts: Mapped[List["ExamAttempt"]] = relationship(
        "ExamAttempt", back_populates="enrollment"
    )


class LearningProgress(BaseModel):
    """Learning progress for each content item."""

    __tablename__ = "learning_progress"

    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enrollments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("contents.id"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), default="not_started", index=True)  # not_started/in_progress/completed
    progress_percent: Mapped[int] = mapped_column(Integer, default=0)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("progress_percent >= 0 AND progress_percent <= 100"),
    )

    # Relationships
    enrollment: Mapped["Enrollment"] = relationship("Enrollment", back_populates="learning_progress")
