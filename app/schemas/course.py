"""Course schemas."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import BaseSchema, IDSchema


class CourseBase(BaseModel):
    """Course base schema."""

    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    scope: str = Field(default="GLOBAL")  # GLOBAL, BRAND, STORE
    content_type: str = Field(default="GENERAL")  # GENERAL, JOB_SKILL, JOB_STANDARD


class CourseCreate(CourseBase):
    """Course creation schema."""

    brand_id: Optional[UUID] = None
    store_id: Optional[UUID] = None
    position_ids: List[UUID] = []


class CourseUpdate(BaseModel):
    """Course update schema."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    scope: Optional[str] = None
    content_type: Optional[str] = None
    status: Optional[str] = None


class CourseResponse(IDSchema):
    """Course response schema."""

    title: str
    description: Optional[str]
    scope: str
    content_type: str
    brand_id: Optional[UUID]
    store_id: Optional[UUID]
    status: str
    created_at: datetime


class CourseDetailResponse(CourseResponse):
    """Course detail response with chapters."""

    chapters: List["ChapterResponse"] = []
    position_names: List[str] = []


# Chapter schemas
class ChapterBase(BaseModel):
    """Chapter base schema."""

    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    sort_order: int = 0


class ChapterCreate(ChapterBase):
    """Chapter creation schema."""

    course_id: UUID


class ChapterUpdate(BaseModel):
    """Chapter update schema."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    sort_order: Optional[int] = None


class ChapterResponse(IDSchema):
    """Chapter response schema."""

    course_id: UUID
    title: str
    description: Optional[str]
    sort_order: int
    contents: List["ContentResponse"] = []


# Content schemas
class ContentBase(BaseModel):
    """Content base schema."""

    title: str = Field(..., min_length=1, max_length=200)
    content_type: str  # video, document, article, quiz
    content_url: Optional[str] = None
    content_text: Optional[str] = None
    duration_minutes: Optional[int] = None
    sort_order: int = 0


class ContentCreate(ContentBase):
    """Content creation schema."""

    chapter_id: UUID


class ContentUpdate(BaseModel):
    """Content update schema."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content_type: Optional[str] = None
    content_url: Optional[str] = None
    content_text: Optional[str] = None
    duration_minutes: Optional[int] = None
    sort_order: Optional[int] = None


class ContentResponse(IDSchema):
    """Content response schema."""

    chapter_id: UUID
    title: str
    content_type: str
    content_url: Optional[str]
    duration_minutes: Optional[int]
    sort_order: int


# Enrollment schemas
class EnrollmentCreate(BaseModel):
    """Enrollment creation schema."""

    user_id: UUID
    course_id: UUID


class EnrollmentResponse(IDSchema):
    """Enrollment response schema."""

    user_id: UUID
    course_id: UUID
    course_title: str
    progress: float
    status: str
    enrolled_at: datetime
    completed_at: Optional[datetime]


# Learning progress schemas
class LearningProgressUpdate(BaseModel):
    """Learning progress update schema."""

    progress: float = Field(..., ge=0, le=100)
    watch_duration: Optional[int] = None


class LearningProgressResponse(IDSchema):
    """Learning progress response schema."""

    enrollment_id: UUID
    content_id: UUID
    content_title: str
    progress: float
    completed: bool
    last_position: Optional[int]


# Update forward references
CourseDetailResponse.model_rebuild()
ChapterResponse.model_rebuild()
