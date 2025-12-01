"""Course management endpoints."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.database import get_db
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.models.content import Course, Chapter, Content, CoursePosition
from app.models.learning import Enrollment, LearningProgress
from app.models.job import Position
from app.models.user import User
from app.schemas.course import (
    CourseCreate,
    CourseDetailResponse,
    CourseResponse,
    CourseUpdate,
    ChapterCreate,
    ChapterResponse,
    ChapterUpdate,
    ContentCreate,
    ContentResponse,
    ContentUpdate,
    EnrollmentCreate,
    EnrollmentResponse,
    LearningProgressUpdate,
    LearningProgressResponse,
)
from app.schemas.common import PaginatedResponse, ResponseBase
from app.api.deps import get_current_user, require_roles

router = APIRouter()


# Course endpoints
@router.get("", response_model=PaginatedResponse[CourseResponse])
async def list_courses(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    scope: str = Query(None),
    content_type: str = Query(None),
    status_filter: str = Query(None, alias="status"),
    search: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedResponse[CourseResponse]:
    """List courses with pagination."""
    query = select(Course).where(Course.is_deleted == False)

    if scope:
        query = query.where(Course.scope == scope)

    if content_type:
        query = query.where(Course.content_type == content_type)

    if status_filter:
        query = query.where(Course.status == status_filter)

    if search:
        query = query.where(Course.title.ilike(f"%{search}%"))

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Apply pagination
    query = query.order_by(Course.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    courses = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[CourseResponse.model_validate(c) for c in courses],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{course_id}", response_model=CourseDetailResponse)
async def get_course(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CourseDetailResponse:
    """Get course by ID with chapters and contents."""
    result = await db.execute(
        select(Course)
        .options(
            selectinload(Course.chapters).selectinload(Chapter.contents)
        )
        .where(
            Course.id == course_id,
            Course.is_deleted == False,
        )
    )
    course = result.scalar_one_or_none()

    if not course:
        raise NotFoundException(detail="课程不存在")

    # Get position names
    position_result = await db.execute(
        select(Position.name)
        .join(CoursePosition, Position.id == CoursePosition.position_id)
        .where(CoursePosition.course_id == course_id)
    )
    position_names = [p[0] for p in position_result.all()]

    # Build response
    chapters_data = []
    for chapter in sorted(course.chapters, key=lambda x: x.sort_order):
        contents_data = [
            ContentResponse(
                id=c.id,
                chapter_id=c.chapter_id,
                title=c.title,
                content_type=c.content_type,
                content_url=c.content_url,
                duration_minutes=c.duration_minutes,
                sort_order=c.sort_order,
            )
            for c in sorted(chapter.contents, key=lambda x: x.sort_order)
        ]
        chapters_data.append(
            ChapterResponse(
                id=chapter.id,
                course_id=chapter.course_id,
                title=chapter.title,
                description=chapter.description,
                sort_order=chapter.sort_order,
                contents=contents_data,
            )
        )

    return CourseDetailResponse(
        id=course.id,
        title=course.title,
        description=course.description,
        scope=course.scope,
        content_type=course.content_type,
        brand_id=course.brand_id,
        store_id=course.store_id,
        status=course.status,
        created_at=course.created_at,
        chapters=chapters_data,
        position_names=position_names,
    )


@router.post("", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
async def create_course(
    request: CourseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> CourseResponse:
    """Create a new course (training department only)."""
    # Validate scope requirements
    if request.scope == "BRAND" and not request.brand_id:
        raise BadRequestException(detail="品牌级课程需要指定品牌")
    if request.scope == "STORE" and not request.store_id:
        raise BadRequestException(detail="门店级课程需要指定门店")

    course = Course(
        title=request.title,
        description=request.description,
        scope=request.scope,
        content_type=request.content_type,
        brand_id=request.brand_id,
        store_id=request.store_id,
        status="draft",
        created_by=current_user.id,
    )

    db.add(course)
    await db.flush()

    # Add position associations
    for position_id in request.position_ids:
        course_position = CoursePosition(
            course_id=course.id,
            position_id=position_id,
        )
        db.add(course_position)

    await db.commit()
    await db.refresh(course)

    return CourseResponse.model_validate(course)


@router.put("/{course_id}", response_model=CourseResponse)
async def update_course(
    course_id: UUID,
    request: CourseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> CourseResponse:
    """Update a course."""
    result = await db.execute(
        select(Course).where(
            Course.id == course_id,
            Course.is_deleted == False,
        )
    )
    course = result.scalar_one_or_none()

    if not course:
        raise NotFoundException(detail="课程不存在")

    # Update fields
    update_data = request.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(course, field, value)

    await db.commit()
    await db.refresh(course)

    return CourseResponse.model_validate(course)


@router.post("/{course_id}/publish", response_model=ResponseBase)
async def publish_course(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> ResponseBase:
    """Publish a course."""
    result = await db.execute(
        select(Course).where(
            Course.id == course_id,
            Course.is_deleted == False,
        )
    )
    course = result.scalar_one_or_none()

    if not course:
        raise NotFoundException(detail="课程不存在")

    course.status = "published"
    await db.commit()

    return ResponseBase(
        success=True,
        message="课程已发布",
    )


@router.delete("/{course_id}", response_model=ResponseBase)
async def delete_course(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> ResponseBase:
    """Soft delete a course."""
    result = await db.execute(
        select(Course).where(
            Course.id == course_id,
            Course.is_deleted == False,
        )
    )
    course = result.scalar_one_or_none()

    if not course:
        raise NotFoundException(detail="课程不存在")

    course.is_deleted = True
    await db.commit()

    return ResponseBase(
        success=True,
        message="课程已删除",
    )


# Chapter endpoints
@router.post("/{course_id}/chapters", response_model=ChapterResponse, status_code=status.HTTP_201_CREATED)
async def create_chapter(
    course_id: UUID,
    request: ChapterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> ChapterResponse:
    """Add a chapter to a course."""
    # Verify course exists
    result = await db.execute(
        select(Course).where(
            Course.id == course_id,
            Course.is_deleted == False,
        )
    )
    if not result.scalar_one_or_none():
        raise NotFoundException(detail="课程不存在")

    chapter = Chapter(
        course_id=course_id,
        title=request.title,
        description=request.description,
        sort_order=request.sort_order,
    )

    db.add(chapter)
    await db.commit()
    await db.refresh(chapter)

    return ChapterResponse(
        id=chapter.id,
        course_id=chapter.course_id,
        title=chapter.title,
        description=chapter.description,
        sort_order=chapter.sort_order,
        contents=[],
    )


# Content endpoints
@router.post("/chapters/{chapter_id}/contents", response_model=ContentResponse, status_code=status.HTTP_201_CREATED)
async def create_content(
    chapter_id: UUID,
    request: ContentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(["super_admin", "brand_admin"])),
) -> ContentResponse:
    """Add content to a chapter."""
    # Verify chapter exists
    result = await db.execute(
        select(Chapter).where(Chapter.id == chapter_id)
    )
    if not result.scalar_one_or_none():
        raise NotFoundException(detail="章节不存在")

    content = Content(
        chapter_id=chapter_id,
        title=request.title,
        content_type=request.content_type,
        content_url=request.content_url,
        content_text=request.content_text,
        duration_minutes=request.duration_minutes,
        sort_order=request.sort_order,
    )

    db.add(content)
    await db.commit()
    await db.refresh(content)

    return ContentResponse.model_validate(content)


# Enrollment endpoints
@router.post("/enroll", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
async def enroll_course(
    request: EnrollmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EnrollmentResponse:
    """Enroll a user in a course."""
    # Verify course exists and is published
    course_result = await db.execute(
        select(Course).where(
            Course.id == request.course_id,
            Course.is_deleted == False,
            Course.status == "published",
        )
    )
    course = course_result.scalar_one_or_none()
    if not course:
        raise NotFoundException(detail="课程不存在或未发布")

    # Check if already enrolled
    existing = await db.execute(
        select(Enrollment).where(
            Enrollment.user_id == request.user_id,
            Enrollment.course_id == request.course_id,
        )
    )
    if existing.scalar_one_or_none():
        raise ConflictException(detail="已报名该课程")

    enrollment = Enrollment(
        user_id=request.user_id,
        course_id=request.course_id,
        status="in_progress",
    )

    db.add(enrollment)
    await db.commit()
    await db.refresh(enrollment)

    return EnrollmentResponse(
        id=enrollment.id,
        user_id=enrollment.user_id,
        course_id=enrollment.course_id,
        course_title=course.title,
        progress=0.0,
        status=enrollment.status,
        enrolled_at=enrollment.enrolled_at,
        completed_at=enrollment.completed_at,
    )


@router.get("/my-courses", response_model=List[EnrollmentResponse])
async def get_my_courses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[EnrollmentResponse]:
    """Get current user's enrolled courses."""
    result = await db.execute(
        select(Enrollment, Course)
        .join(Course, Enrollment.course_id == Course.id)
        .where(Enrollment.user_id == current_user.id)
        .order_by(Enrollment.enrolled_at.desc())
    )
    rows = result.all()

    return [
        EnrollmentResponse(
            id=enrollment.id,
            user_id=enrollment.user_id,
            course_id=enrollment.course_id,
            course_title=course.title,
            progress=enrollment.progress or 0.0,
            status=enrollment.status,
            enrolled_at=enrollment.enrolled_at,
            completed_at=enrollment.completed_at,
        )
        for enrollment, course in rows
    ]


# Learning progress endpoints
@router.post("/progress/{content_id}", response_model=ResponseBase)
async def update_learning_progress(
    content_id: UUID,
    request: LearningProgressUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResponseBase:
    """Update learning progress for a content item."""
    # Verify content exists and get enrollment
    content_result = await db.execute(
        select(Content, Chapter, Course)
        .join(Chapter, Content.chapter_id == Chapter.id)
        .join(Course, Chapter.course_id == Course.id)
        .where(Content.id == content_id)
    )
    row = content_result.one_or_none()

    if not row:
        raise NotFoundException(detail="内容不存在")

    content, chapter, course = row

    # Get enrollment
    enrollment_result = await db.execute(
        select(Enrollment).where(
            Enrollment.user_id == current_user.id,
            Enrollment.course_id == course.id,
        )
    )
    enrollment = enrollment_result.scalar_one_or_none()

    if not enrollment:
        raise BadRequestException(detail="未报名该课程")

    # Update or create progress
    progress_result = await db.execute(
        select(LearningProgress).where(
            LearningProgress.enrollment_id == enrollment.id,
            LearningProgress.content_id == content_id,
        )
    )
    progress = progress_result.scalar_one_or_none()

    if progress:
        progress.progress = request.progress
        if request.watch_duration:
            progress.watch_duration = (progress.watch_duration or 0) + request.watch_duration
        progress.completed = request.progress >= 100
    else:
        progress = LearningProgress(
            enrollment_id=enrollment.id,
            content_id=content_id,
            progress=request.progress,
            watch_duration=request.watch_duration or 0,
            completed=request.progress >= 100,
        )
        db.add(progress)

    # Update overall enrollment progress
    all_contents_result = await db.execute(
        select(func.count(Content.id))
        .join(Chapter, Content.chapter_id == Chapter.id)
        .where(Chapter.course_id == course.id)
    )
    total_contents = all_contents_result.scalar() or 1

    completed_result = await db.execute(
        select(func.count(LearningProgress.id))
        .where(
            LearningProgress.enrollment_id == enrollment.id,
            LearningProgress.completed == True,
        )
    )
    completed_count = completed_result.scalar() or 0

    enrollment.progress = (completed_count / total_contents) * 100

    if enrollment.progress >= 100:
        enrollment.status = "completed"
        from datetime import datetime
        enrollment.completed_at = datetime.utcnow()

    await db.commit()

    return ResponseBase(
        success=True,
        message="学习进度已更新",
    )
