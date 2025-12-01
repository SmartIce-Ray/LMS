"""Exam models: Exam, Question, ExamAttempt, ExamAnswer."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.content import Course
    from app.models.learning import Enrollment


class Exam(BaseModel):
    """Exam definition."""

    __tablename__ = "exams"

    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    time_limit_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    passing_score: Mapped[int] = mapped_column(Integer, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=2)  # Max retakes
    shuffle_questions: Mapped[bool] = mapped_column(Boolean, default=True)
    show_answer_after: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)  # draft/active/archived

    # Relationships
    questions: Mapped[List["Question"]] = relationship(
        "Question", back_populates="exam", cascade="all, delete-orphan"
    )
    attempts: Mapped[List["ExamAttempt"]] = relationship(
        "ExamAttempt", back_populates="exam"
    )


class Question(BaseModel):
    """Exam question entity."""

    __tablename__ = "questions"

    exam_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("exams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_type: Mapped[str] = mapped_column(String(20), nullable=False)  # single/multi/true_false/fill
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[Optional[dict]] = mapped_column(JSONB)  # [{"key": "A", "text": "..."}, ...]
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    explanation: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[Optional[int]] = mapped_column(Integer)

    # Relationships
    exam: Mapped["Exam"] = relationship("Exam", back_populates="questions")
    answers: Mapped[List["ExamAnswer"]] = relationship(
        "ExamAnswer", back_populates="question"
    )


class ExamAttempt(BaseModel):
    """Exam attempt record."""

    __tablename__ = "exam_attempts"

    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("enrollments.id"),
        nullable=False,
        index=True,
    )
    exam_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("exams.id"),
        nullable=False,
        index=True,
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    total_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    is_passed: Mapped[Optional[bool]] = mapped_column(Boolean)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    time_spent_seconds: Mapped[Optional[int]] = mapped_column(Integer)

    # Relationships
    enrollment: Mapped["Enrollment"] = relationship("Enrollment", back_populates="exam_attempts")
    exam: Mapped["Exam"] = relationship("Exam", back_populates="attempts")
    answers: Mapped[List["ExamAnswer"]] = relationship(
        "ExamAnswer", back_populates="attempt", cascade="all, delete-orphan"
    )


class ExamAnswer(BaseModel):
    """Individual answer record."""

    __tablename__ = "exam_answers"

    attempt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("exam_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("questions.id"),
        nullable=False,
        index=True,
    )
    answer_given: Mapped[Optional[str]] = mapped_column(Text)
    is_correct: Mapped[Optional[bool]] = mapped_column(Boolean)
    score_earned: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))

    # Relationships
    attempt: Mapped["ExamAttempt"] = relationship("ExamAttempt", back_populates="answers")
    question: Mapped["Question"] = relationship("Question", back_populates="answers")
