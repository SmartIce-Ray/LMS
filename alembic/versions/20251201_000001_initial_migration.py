"""Initial migration - create all tables.

Revision ID: 20251201_000001
Revises:
Create Date: 2025-12-01 00:00:01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20251201_000001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Organization tables
    op.create_table(
        'companies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('code', sa.String(50), unique=True, nullable=False),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean, default=False),
    )

    op.create_table(
        'brands',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('companies.id'), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('code', sa.String(50), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('logo_url', sa.String(500)),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean, default=False),
    )
    op.create_index('ix_brands_company_id', 'brands', ['company_id'])

    op.create_table(
        'stores',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('brand_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('brands.id'), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('code', sa.String(50), nullable=False),
        sa.Column('address', sa.String(500)),
        sa.Column('phone', sa.String(20)),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean, default=False),
    )
    op.create_index('ix_stores_brand_id', 'stores', ['brand_id'])

    # Job tables
    op.create_table(
        'job_levels',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('code', sa.String(20), unique=True, nullable=False),
        sa.Column('rank', sa.Integer, nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('min_months_required', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'job_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('code', sa.String(20), unique=True, nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'positions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('brand_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('brands.id')),
        sa.Column('job_level_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('job_levels.id'), nullable=False),
        sa.Column('job_category_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('job_categories.id')),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('code', sa.String(50), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_positions_brand_id', 'positions', ['brand_id'])
    op.create_index('ix_positions_job_level_id', 'positions', ['job_level_id'])

    # User tables
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('username', sa.String(50), unique=True, nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('phone', sa.String(20)),
        sa.Column('email', sa.String(100)),
        sa.Column('avatar_url', sa.String(500)),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean, default=False),
    )
    op.create_index('ix_users_username', 'users', ['username'])
    op.create_index('ix_users_phone', 'users', ['phone'])

    op.create_table(
        'user_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('store_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('stores.id'), nullable=False),
        sa.Column('position_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('positions.id'), nullable=False),
        sa.Column('is_primary', sa.Boolean, default=True),
        sa.Column('start_date', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('end_date', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_user_assignments_user_id', 'user_assignments', ['user_id'])
    op.create_index('ix_user_assignments_store_id', 'user_assignments', ['store_id'])

    # Role and permission tables
    op.create_table(
        'roles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(50), unique=True, nullable=False),
        sa.Column('display_name', sa.String(100)),
        sa.Column('description', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'permissions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(100), unique=True, nullable=False),
        sa.Column('resource', sa.String(50), nullable=False),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'role_permissions',
        sa.Column('role_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('roles.id'), primary_key=True),
        sa.Column('permission_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('permissions.id'), primary_key=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'user_roles',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('role_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('roles.id'), primary_key=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    # Content tables
    op.create_table(
        'courses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('scope', sa.String(20), default='GLOBAL'),
        sa.Column('content_type', sa.String(20), default='GENERAL'),
        sa.Column('brand_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('brands.id')),
        sa.Column('store_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('stores.id')),
        sa.Column('status', sa.String(20), default='draft'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean, default=False),
    )
    op.create_index('ix_courses_scope', 'courses', ['scope'])
    op.create_index('ix_courses_brand_id', 'courses', ['brand_id'])

    op.create_table(
        'course_positions',
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id'), primary_key=True),
        sa.Column('position_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('positions.id'), primary_key=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'chapters',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id'), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('sort_order', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_chapters_course_id', 'chapters', ['course_id'])

    op.create_table(
        'contents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('chapter_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('chapters.id'), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('content_type', sa.String(20), nullable=False),
        sa.Column('content_url', sa.String(500)),
        sa.Column('content_text', sa.Text),
        sa.Column('duration_minutes', sa.Integer),
        sa.Column('sort_order', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_contents_chapter_id', 'contents', ['chapter_id'])

    # Learning tables
    op.create_table(
        'enrollments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id'), nullable=False),
        sa.Column('status', sa.String(20), default='in_progress'),
        sa.Column('progress', sa.Float, default=0),
        sa.Column('enrolled_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_enrollments_user_id', 'enrollments', ['user_id'])
    op.create_index('ix_enrollments_course_id', 'enrollments', ['course_id'])
    op.create_unique_constraint('uq_enrollments_user_course', 'enrollments', ['user_id', 'course_id'])

    op.create_table(
        'learning_progress',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('enrollment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('enrollments.id'), nullable=False),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('contents.id'), nullable=False),
        sa.Column('progress', sa.Float, default=0),
        sa.Column('completed', sa.Boolean, default=False),
        sa.Column('watch_duration', sa.Integer, default=0),
        sa.Column('last_position', sa.Integer),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_learning_progress_enrollment_id', 'learning_progress', ['enrollment_id'])

    # Exam tables
    op.create_table(
        'exams',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id')),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('exam_type', sa.String(20), default='course'),
        sa.Column('passing_score', sa.Float, default=60),
        sa.Column('time_limit_minutes', sa.Integer),
        sa.Column('max_attempts', sa.Integer, default=3),
        sa.Column('status', sa.String(20), default='draft'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean, default=False),
    )
    op.create_index('ix_exams_course_id', 'exams', ['course_id'])

    op.create_table(
        'questions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('exam_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('exams.id'), nullable=False),
        sa.Column('question_type', sa.String(20), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('options', postgresql.JSONB),
        sa.Column('correct_answer', sa.Text, nullable=False),
        sa.Column('points', sa.Float, default=1),
        sa.Column('explanation', sa.Text),
        sa.Column('sort_order', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_questions_exam_id', 'questions', ['exam_id'])

    op.create_table(
        'exam_attempts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('exam_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('exams.id'), nullable=False),
        sa.Column('attempt_number', sa.Integer, default=1),
        sa.Column('score', sa.Float),
        sa.Column('passed', sa.Boolean),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('submitted_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_exam_attempts_user_id', 'exam_attempts', ['user_id'])
    op.create_index('ix_exam_attempts_exam_id', 'exam_attempts', ['exam_id'])

    op.create_table(
        'exam_answers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('attempt_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('exam_attempts.id'), nullable=False),
        sa.Column('question_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('questions.id'), nullable=False),
        sa.Column('answer', sa.Text),
        sa.Column('is_correct', sa.Boolean),
        sa.Column('points_earned', sa.Float, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_exam_answers_attempt_id', 'exam_answers', ['attempt_id'])

    # Mentor tables
    op.create_table(
        'mentor_assignments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('mentee_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('mentor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('store_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('stores.id'), nullable=False),
        sa.Column('assigned_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('start_date', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('end_date', sa.TIMESTAMP(timezone=True)),
        sa.Column('notes', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_mentor_assignments_mentee_id', 'mentor_assignments', ['mentee_id'])
    op.create_index('ix_mentor_assignments_mentor_id', 'mentor_assignments', ['mentor_id'])

    op.create_table(
        'mentor_evaluations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('assignment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('mentor_assignments.id'), nullable=False),
        sa.Column('evaluation_date', sa.Date, nullable=False),
        sa.Column('skill_mastery_score', sa.Float, nullable=False),
        sa.Column('work_attitude_score', sa.Float, nullable=False),
        sa.Column('team_collaboration_score', sa.Float, nullable=False),
        sa.Column('overall_score', sa.Float, nullable=False),
        sa.Column('comments', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_mentor_evaluations_assignment_id', 'mentor_evaluations', ['assignment_id'])

    # Practical exam tables
    op.create_table(
        'practical_exam_templates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('position_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('positions.id'), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('passing_score', sa.Float, default=60),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'practical_exam_items',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('template_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('practical_exam_templates.id'), nullable=False),
        sa.Column('item_name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('max_score', sa.Float, default=10),
        sa.Column('sort_order', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'practical_exam_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('template_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('practical_exam_templates.id'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('evaluator_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('total_score', sa.Float),
        sa.Column('passed', sa.Boolean),
        sa.Column('comments', sa.Text),
        sa.Column('evaluated_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'practical_exam_scores',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('record_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('practical_exam_records.id'), nullable=False),
        sa.Column('item_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('practical_exam_items.id'), nullable=False),
        sa.Column('score', sa.Float, nullable=False),
        sa.Column('notes', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    # Training path tables
    op.create_table(
        'training_paths',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('position_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('positions.id'), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('total_weeks', sa.Integer, default=8),
        sa.Column('status', sa.String(20), default='active'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'training_stages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('path_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('training_paths.id'), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('week_start', sa.Integer, nullable=False),
        sa.Column('week_end', sa.Integer, nullable=False),
        sa.Column('sort_order', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'stage_courses',
        sa.Column('stage_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('training_stages.id'), primary_key=True),
        sa.Column('course_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('courses.id'), primary_key=True),
        sa.Column('is_required', sa.Boolean, default=True),
        sa.Column('sort_order', sa.Integer, default=0),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        'user_training_progress',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('path_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('training_paths.id'), nullable=False),
        sa.Column('current_stage_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('training_stages.id')),
        sa.Column('current_week', sa.Integer, default=1),
        sa.Column('status', sa.String(20), default='in_progress'),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_user_training_progress_user_id', 'user_training_progress', ['user_id'])

    # Notification tables
    op.create_table(
        'user_registrations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('username', sa.String(50), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('phone', sa.String(20)),
        sa.Column('store_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('stores.id'), nullable=False),
        sa.Column('position_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('positions.id'), nullable=False),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('approved_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id')),
        sa.Column('rejection_reason', sa.Text),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )

    op.create_table(
        'notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('notification_type', sa.String(50), nullable=False),
        sa.Column('reference_type', sa.String(50)),
        sa.Column('reference_id', postgresql.UUID(as_uuid=True)),
        sa.Column('is_read', sa.Boolean, default=False),
        sa.Column('read_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_notifications_user_id', 'notifications', ['user_id'])
    op.create_index('ix_notifications_is_read', 'notifications', ['is_read'])

    op.create_table(
        'learning_tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('task_type', sa.String(50), nullable=False),
        sa.Column('reference_type', sa.String(50), nullable=False),
        sa.Column('reference_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('due_date', sa.Date),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True)),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index('ix_learning_tasks_user_id', 'learning_tasks', ['user_id'])
    op.create_index('ix_learning_tasks_status', 'learning_tasks', ['status'])


def downgrade() -> None:
    # Drop all tables in reverse order
    op.drop_table('learning_tasks')
    op.drop_table('notifications')
    op.drop_table('user_registrations')
    op.drop_table('user_training_progress')
    op.drop_table('stage_courses')
    op.drop_table('training_stages')
    op.drop_table('training_paths')
    op.drop_table('practical_exam_scores')
    op.drop_table('practical_exam_records')
    op.drop_table('practical_exam_items')
    op.drop_table('practical_exam_templates')
    op.drop_table('mentor_evaluations')
    op.drop_table('mentor_assignments')
    op.drop_table('exam_answers')
    op.drop_table('exam_attempts')
    op.drop_table('questions')
    op.drop_table('exams')
    op.drop_table('learning_progress')
    op.drop_table('enrollments')
    op.drop_table('contents')
    op.drop_table('chapters')
    op.drop_table('course_positions')
    op.drop_table('courses')
    op.drop_table('user_roles')
    op.drop_table('role_permissions')
    op.drop_table('permissions')
    op.drop_table('roles')
    op.drop_table('user_assignments')
    op.drop_table('users')
    op.drop_table('positions')
    op.drop_table('job_categories')
    op.drop_table('job_levels')
    op.drop_table('stores')
    op.drop_table('brands')
    op.drop_table('companies')
