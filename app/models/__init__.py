"""SQLAlchemy models for SmartIce LMS."""

from app.models.base import BaseModel, TimestampMixin, SoftDeleteMixin
from app.models.organization import Company, Brand, Store
from app.models.job import JobLevel, JobCategory, Position
from app.models.user import User, UserAssignment, Role, Permission, RolePermission, UserRole
from app.models.content import ContentScope, ContentType, Course, CoursePosition, Chapter, Content
from app.models.learning import Enrollment, LearningProgress
from app.models.exam import Exam, Question, ExamAttempt, ExamAnswer
from app.models.mentor import MentorAssignment, MentorEvaluation
from app.models.practical import PracticalExamTemplate, PracticalExamItem, PracticalExamRecord, PracticalExamScore
from app.models.training import TrainingPath, TrainingStage, StageCourse, UserTrainingProgress
from app.models.notification import UserRegistration, Notification, LearningTask

__all__ = [
    # Base
    "BaseModel",
    "TimestampMixin",
    "SoftDeleteMixin",
    # Organization
    "Company",
    "Brand",
    "Store",
    # Job
    "JobLevel",
    "JobCategory",
    "Position",
    # User
    "User",
    "UserAssignment",
    "Role",
    "Permission",
    "RolePermission",
    "UserRole",
    # Content
    "ContentScope",
    "ContentType",
    "Course",
    "CoursePosition",
    "Chapter",
    "Content",
    # Learning
    "Enrollment",
    "LearningProgress",
    # Exam
    "Exam",
    "Question",
    "ExamAttempt",
    "ExamAnswer",
    # Mentor
    "MentorAssignment",
    "MentorEvaluation",
    # Practical
    "PracticalExamTemplate",
    "PracticalExamItem",
    "PracticalExamRecord",
    "PracticalExamScore",
    # Training
    "TrainingPath",
    "TrainingStage",
    "StageCourse",
    "UserTrainingProgress",
    # Notification
    "UserRegistration",
    "Notification",
    "LearningTask",
]
