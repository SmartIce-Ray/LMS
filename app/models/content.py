"""Training content models: Course, Chapter, Content."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.organization import Brand, Store
    from app.models.job import Position, JobLevel
    from app.models.learning import Enrollment


class ContentScope(BaseModel):
    """Content scope definition (GLOBAL/BRAND/STORE)."""

    __tablename__ = "content_scopes"

    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    courses: Mapped[List["Course"]] = relationship("Course", back_populates="scope")


class ContentType(BaseModel):
    """Content type definition (STD/SKL)."""

    __tablename__ = "content_types"

    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    courses: Mapped[List["Course"]] = relationship("Course", back_populates="content_type")


class Course(BaseModel):
    """Course/Training module entity."""

    __tablename__ = "courses"

    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    scope_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("content_scopes.id"),
        nullable=False,
        index=True,
    )
    type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("content_types.id"),
        nullable=False,
        index=True,
    )
    brand_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("brands.id"),
        index=True,
    )
    store_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id"),
        index=True,
    )
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    passing_score: Mapped[int] = mapped_column(Integer, default=80)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    version: Mapped[str] = mapped_column(String(20), default="1.0")
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
    )

    # Relationships
    scope: Mapped["ContentScope"] = relationship("ContentScope", back_populates="courses")
    content_type: Mapped["ContentType"] = relationship("ContentType", back_populates="courses")
    chapters: Mapped[List["Chapter"]] = relationship(
        "Chapter", back_populates="course", cascade="all, delete-orphan"
    )
    course_positions: Mapped[List["CoursePosition"]] = relationship(
        "CoursePosition", back_populates="course", cascade="all, delete-orphan"
    )
    enrollments: Mapped[List["Enrollment"]] = relationship(
        "Enrollment", back_populates="course"
    )


class CoursePosition(BaseModel):
    """Course-Position association with level constraints."""

    __tablename__ = "course_positions"

    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("positions.id"),
        index=True,
    )
    min_level_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_levels.id"),
    )
    max_level_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_levels.id"),
    )
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    course: Mapped["Course"] = relationship("Course", back_populates="course_positions")


class Chapter(BaseModel):
    """Course chapter entity."""

    __tablename__ = "chapters"

    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    course: Mapped["Course"] = relationship("Course", back_populates="chapters")
    contents: Mapped[List["Content"]] = relationship(
        "Content", back_populates="chapter", cascade="all, delete-orphan"
    )


class Content(BaseModel):
    """Learning content entity (video/text/image/pdf)."""

    __tablename__ = "contents"

    chapter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    content_format: Mapped[str] = mapped_column(String(20), nullable=False)  # text/video/image/pdf/checklist
    content_body: Mapped[Optional[str]] = mapped_column(Text)
    media_url: Mapped[Optional[str]] = mapped_column(String(500))
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)

    # Relationships
    chapter: Mapped["Chapter"] = relationship("Chapter", back_populates="contents")
