# SmartIce LMS 数据库设计文档

## 概述

本文档描述 SmartIce LMS 系统的完整数据库架构设计，严格遵循第三范式(3NF)。

- **数据库**: PostgreSQL 15+
- **主键策略**: UUID
- **时间字段**: TIMESTAMPTZ (带时区)
- **软删除**: 通过 status 字段实现

---

## ER 关系图

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│  companies  │──1:N──│   brands    │──1:N──│   stores    │
└─────────────┘       └─────────────┘       └─────────────┘
                                                   │
                                                   │ 1:N
                                                   ▼
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│ job_levels  │       │job_categories│──1:N──│  positions  │
└─────────────┘       └─────────────┘       └─────────────┘
      │                                            │
      │                                            │
      └──────────────────┬─────────────────────────┘
                         │
                         ▼
                  ┌─────────────────┐
                  │ user_assignments│
                  └────────┬────────┘
                           │ N:1
                           ▼
                    ┌─────────────┐
                    │    users    │
                    └─────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
         ▼                 ▼                 ▼
  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
  │ enrollments │   │ user_roles  │   │  (未来扩展) │
  └──────┬──────┘   └─────────────┘   └─────────────┘
         │
         │ 1:N
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌─────────────┐
│progress│ │exam_attempts│
└────────┘ └─────────────┘


┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│   courses   │──1:N──│  chapters   │──1:N──│  contents   │
└──────┬──────┘       └─────────────┘       └─────────────┘
       │
       │ 1:N
       ▼
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│    exams    │──1:N──│  questions  │       │exam_answers │
└─────────────┘       └─────────────┘       └─────────────┘
```

---

## 表结构详细设计

### 1. 组织架构模块

#### 1.1 companies (企业)

```sql
CREATE TABLE companies (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(100) NOT NULL,
    legal_name      VARCHAR(200),               -- 法定名称
    unified_code    VARCHAR(50),                -- 统一社会信用代码
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE companies IS '企业表';
COMMENT ON COLUMN companies.status IS 'active/inactive';
```

#### 1.2 brands (品牌)

```sql
CREATE TABLE brands (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name            VARCHAR(100) NOT NULL,
    code            VARCHAR(20) UNIQUE NOT NULL,
    description     TEXT,
    logo_url        VARCHAR(500),
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_brands_company_id ON brands(company_id);
CREATE INDEX idx_brands_status ON brands(status);

COMMENT ON TABLE brands IS '品牌表';
COMMENT ON COLUMN brands.code IS '品牌代码，如 YBL_HG (野百灵火锅)';
```

#### 1.3 stores (门店)

```sql
CREATE TABLE stores (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_id        UUID NOT NULL REFERENCES brands(id) ON DELETE CASCADE,
    name            VARCHAR(100) NOT NULL,
    code            VARCHAR(20) UNIQUE NOT NULL,
    address         VARCHAR(500),
    city            VARCHAR(50),
    district        VARCHAR(50),
    phone           VARCHAR(20),
    status          VARCHAR(20) DEFAULT 'active',
    opening_date    DATE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_stores_brand_id ON stores(brand_id);
CREATE INDEX idx_stores_city ON stores(city);
CREATE INDEX idx_stores_status ON stores(status);

COMMENT ON TABLE stores IS '门店表';
COMMENT ON COLUMN stores.status IS 'active/closed/preparing';
```

---

### 2. 职级与岗位模块

#### 2.1 job_levels (职级)

```sql
CREATE TABLE job_levels (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code                VARCHAR(10) UNIQUE NOT NULL,
    name                VARCHAR(50) NOT NULL,
    sort_order          INTEGER NOT NULL,
    min_salary          DECIMAL(10,2),
    max_salary          DECIMAL(10,2),
    min_tenure_months   INTEGER,
    description         TEXT,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_job_levels_sort ON job_levels(sort_order);

COMMENT ON TABLE job_levels IS '职级表';
COMMENT ON COLUMN job_levels.code IS 'INTERN/L1/L2/L3/L4/L5/L5_PLUS';
COMMENT ON COLUMN job_levels.min_tenure_months IS '晋升该职级的最少任职月数';
```

**初始数据:**
```sql
INSERT INTO job_levels (code, name, sort_order, min_salary, max_salary, min_tenure_months) VALUES
('INTERN', '实习', 0, 2500, 3000, NULL),
('L1', '正式基础员工', 1, 3500, 4500, 1),
('L2', '骨干员工', 2, 5000, 7000, 3),
('L3', '主管', 3, 7000, 10000, 6),
('L4', '店长/厨师长', 4, 10000, 18000, 12),
('L5', '区域经理', 5, 15000, 30000, 24),
('L5_PLUS', '企业核心管理', 6, 25000, NULL, NULL);
```

#### 2.2 job_categories (岗位大类)

```sql
CREATE TABLE job_categories (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code            VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(50) NOT NULL,
    description     TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE job_categories IS '岗位大类表';
COMMENT ON COLUMN job_categories.code IS 'FOH(前厅)/BOH(后厨)';
```

**初始数据:**
```sql
INSERT INTO job_categories (code, name, description) VALUES
('FOH', '前厅', '前厅服务岗位'),
('BOH', '后厨', '后厨生产岗位');
```

#### 2.3 positions (岗位)

```sql
CREATE TABLE positions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category_id         UUID NOT NULL REFERENCES job_categories(id),
    code                VARCHAR(30) UNIQUE NOT NULL,
    name                VARCHAR(50) NOT NULL,
    description         TEXT,
    min_level_id        UUID REFERENCES job_levels(id),
    is_management       BOOLEAN DEFAULT FALSE,
    sort_order          INTEGER DEFAULT 0,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_positions_category_id ON positions(category_id);

COMMENT ON TABLE positions IS '岗位表';
COMMENT ON COLUMN positions.min_level_id IS '该岗位最低职级要求';
COMMENT ON COLUMN positions.is_management IS '是否管理岗';
```

**初始数据示例:**
```sql
-- 前厅岗位
INSERT INTO positions (category_id, code, name, sort_order) VALUES
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_GREETER', '迎宾', 1),
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_SERVER', '服务员', 2),
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_RUNNER', '传菜', 3),
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_BAR', '水吧', 4),
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_CASHIER', '收银', 5),
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_SUPERVISOR', '前厅主管', 6),
((SELECT id FROM job_categories WHERE code='FOH'), 'FOH_MANAGER', '店长', 7);

-- 后厨岗位
INSERT INTO positions (category_id, code, name, sort_order) VALUES
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_PREP', '切配', 1),
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_WOK', '热菜/炒锅', 2),
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_COLD', '凉菜', 3),
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_SNACK', '小吃', 4),
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_WASH', '洗消', 5),
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_SUPERVISOR', '后厨主管', 6),
((SELECT id FROM job_categories WHERE code='BOH'), 'BOH_CHEF', '厨师长', 7);
```

---

### 3. 用户与权限模块

#### 3.1 users (用户/员工)

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_no     VARCHAR(20) UNIQUE,
    username        VARCHAR(50) UNIQUE NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    name            VARCHAR(50) NOT NULL,
    phone           VARCHAR(20),
    email           VARCHAR(100),
    gender          VARCHAR(10),
    birth_date      DATE,
    id_card         VARCHAR(20),
    education       VARCHAR(20),
    photo_url       VARCHAR(500),
    status          VARCHAR(20) DEFAULT 'active',
    hire_date       DATE,
    resign_date     DATE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_users_status ON users(status);
CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_users_employee_no ON users(employee_no);

COMMENT ON TABLE users IS '用户/员工表';
COMMENT ON COLUMN users.status IS 'active/resigned/suspended';
COMMENT ON COLUMN users.gender IS 'male/female';
```

#### 3.2 user_assignments (员工任职记录)

```sql
CREATE TABLE user_assignments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    store_id        UUID NOT NULL REFERENCES stores(id),
    position_id     UUID NOT NULL REFERENCES positions(id),
    job_level_id    UUID NOT NULL REFERENCES job_levels(id),
    is_current      BOOLEAN DEFAULT TRUE,
    start_date      DATE NOT NULL,
    end_date        DATE,
    salary          DECIMAL(10,2),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_user_assignments_user_id ON user_assignments(user_id);
CREATE INDEX idx_user_assignments_store_id ON user_assignments(store_id);
CREATE INDEX idx_user_assignments_is_current ON user_assignments(is_current) WHERE is_current = TRUE;

COMMENT ON TABLE user_assignments IS '员工任职记录表，支持调岗历史';
COMMENT ON COLUMN user_assignments.is_current IS '是否当前任职';
```

#### 3.3 roles (角色)

```sql
CREATE TABLE roles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code            VARCHAR(30) UNIQUE NOT NULL,
    name            VARCHAR(50) NOT NULL,
    scope           VARCHAR(20) NOT NULL,
    description     TEXT,
    is_system       BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE roles IS '角色表';
COMMENT ON COLUMN roles.scope IS 'global/brand/store/self';
COMMENT ON COLUMN roles.is_system IS '是否系统内置角色';
```

**初始数据:**
```sql
INSERT INTO roles (code, name, scope, is_system, description) VALUES
('super_admin', '超级管理员', 'global', TRUE, '系统最高权限'),
('brand_admin', '品牌管理员', 'brand', TRUE, '管理单个品牌'),
('store_manager', '店长', 'store', TRUE, '管理单个门店'),
('supervisor', '主管', 'store', TRUE, '门店主管'),
('trainer', '培训师', 'store', TRUE, '课程管理权限'),
('employee', '员工', 'self', TRUE, '普通员工学习权限');
```

#### 3.4 permissions (权限)

```sql
CREATE TABLE permissions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code            VARCHAR(50) UNIQUE NOT NULL,
    name            VARCHAR(100) NOT NULL,
    resource        VARCHAR(30) NOT NULL,
    action          VARCHAR(20) NOT NULL,
    description     TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE permissions IS '权限表';
COMMENT ON COLUMN permissions.code IS '格式: resource:action，如 brand:read';
```

**初始数据:**
```sql
INSERT INTO permissions (code, name, resource, action) VALUES
-- 品牌管理
('brand:read', '查看品牌', 'brand', 'read'),
('brand:create', '创建品牌', 'brand', 'create'),
('brand:update', '更新品牌', 'brand', 'update'),
('brand:delete', '删除品牌', 'brand', 'delete'),
-- 门店管理
('store:read', '查看门店', 'store', 'read'),
('store:create', '创建门店', 'store', 'create'),
('store:update', '更新门店', 'store', 'update'),
('store:delete', '删除门店', 'store', 'delete'),
-- 用户管理
('user:read', '查看用户', 'user', 'read'),
('user:create', '创建用户', 'user', 'create'),
('user:update', '更新用户', 'user', 'update'),
('user:delete', '删除用户', 'user', 'delete'),
('user:manage_role', '管理用户角色', 'user', 'manage_role'),
-- 课程管理
('course:read', '查看课程', 'course', 'read'),
('course:create', '创建课程', 'course', 'create'),
('course:update', '更新课程', 'course', 'update'),
('course:delete', '删除课程', 'course', 'delete'),
('course:publish', '发布课程', 'course', 'publish'),
-- 考试管理
('exam:read', '查看考试', 'exam', 'read'),
('exam:create', '创建考试', 'exam', 'create'),
('exam:manage', '管理考试', 'exam', 'manage'),
-- 学习
('learning:enroll', '报名课程', 'learning', 'enroll'),
('learning:progress', '更新学习进度', 'learning', 'progress');
```

#### 3.5 role_permissions (角色-权限关联)

```sql
CREATE TABLE role_permissions (
    role_id         UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id   UUID NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (role_id, permission_id)
);

CREATE INDEX idx_role_permissions_role_id ON role_permissions(role_id);

COMMENT ON TABLE role_permissions IS '角色权限关联表';
```

#### 3.6 user_roles (用户-角色关联)

```sql
CREATE TABLE user_roles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id         UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    brand_id        UUID REFERENCES brands(id),
    store_id        UUID REFERENCES stores(id),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, role_id, COALESCE(brand_id, '00000000-0000-0000-0000-000000000000'),
            COALESCE(store_id, '00000000-0000-0000-0000-000000000000'))
);

CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_user_roles_role_id ON user_roles(role_id);
CREATE INDEX idx_user_roles_brand_id ON user_roles(brand_id);
CREATE INDEX idx_user_roles_store_id ON user_roles(store_id);

COMMENT ON TABLE user_roles IS '用户角色关联表';
COMMENT ON COLUMN user_roles.brand_id IS '限定品牌范围，NULL表示不限';
COMMENT ON COLUMN user_roles.store_id IS '限定门店范围，NULL表示不限';
```

---

### 4. 培训内容模块

#### 4.1 content_scopes (内容作用域)

```sql
CREATE TABLE content_scopes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code            VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(50) NOT NULL,
    description     TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE content_scopes IS '内容作用域表';
```

**初始数据:**
```sql
INSERT INTO content_scopes (code, name, description) VALUES
('GLOBAL', '通用', '所有品牌共享'),
('BRAND', '品牌专属', '仅特定品牌可见'),
('STORE', '门店特定', '仅特定门店可见');
```

#### 4.2 content_types (内容类型)

```sql
CREATE TABLE content_types (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code            VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(50) NOT NULL,
    description     TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

COMMENT ON TABLE content_types IS '内容类型表';
```

**初始数据:**
```sql
INSERT INTO content_types (code, name, description) VALUES
('STD', '标准', '规范性内容，必须掌握'),
('SKL', '技巧', '最佳实践，提升效率');
```

#### 4.3 courses (课程/培训模块)

```sql
CREATE TABLE courses (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code                VARCHAR(50) UNIQUE NOT NULL,
    title               VARCHAR(200) NOT NULL,
    description         TEXT,
    scope_id            UUID NOT NULL REFERENCES content_scopes(id),
    type_id             UUID NOT NULL REFERENCES content_types(id),
    brand_id            UUID REFERENCES brands(id),
    store_id            UUID REFERENCES stores(id),
    duration_minutes    INTEGER,
    passing_score       INTEGER DEFAULT 80,
    is_required         BOOLEAN DEFAULT FALSE,
    status              VARCHAR(20) DEFAULT 'draft',
    version             VARCHAR(20) DEFAULT '1.0',
    published_at        TIMESTAMPTZ,
    created_by          UUID REFERENCES users(id),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_courses_scope_id ON courses(scope_id);
CREATE INDEX idx_courses_type_id ON courses(type_id);
CREATE INDEX idx_courses_brand_id ON courses(brand_id);
CREATE INDEX idx_courses_store_id ON courses(store_id);
CREATE INDEX idx_courses_status ON courses(status);

COMMENT ON TABLE courses IS '课程/培训模块表';
COMMENT ON COLUMN courses.scope_id IS 'GLOBAL时brand_id和store_id为NULL';
COMMENT ON COLUMN courses.status IS 'draft/published/archived';

-- 约束: 确保作用域一致性
ALTER TABLE courses ADD CONSTRAINT chk_course_scope CHECK (
    (scope_id IN (SELECT id FROM content_scopes WHERE code = 'GLOBAL')
     AND brand_id IS NULL AND store_id IS NULL)
    OR
    (scope_id IN (SELECT id FROM content_scopes WHERE code = 'BRAND')
     AND brand_id IS NOT NULL AND store_id IS NULL)
    OR
    (scope_id IN (SELECT id FROM content_scopes WHERE code = 'STORE')
     AND store_id IS NOT NULL)
);
```

#### 4.4 course_positions (课程-岗位关联)

```sql
CREATE TABLE course_positions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id       UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    position_id     UUID REFERENCES positions(id),
    min_level_id    UUID REFERENCES job_levels(id),
    max_level_id    UUID REFERENCES job_levels(id),
    is_required     BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(course_id, position_id)
);

CREATE INDEX idx_course_positions_course_id ON course_positions(course_id);
CREATE INDEX idx_course_positions_position_id ON course_positions(position_id);

COMMENT ON TABLE course_positions IS '课程岗位关联表';
COMMENT ON COLUMN course_positions.position_id IS 'NULL表示全员必修';
```

#### 4.5 chapters (章节)

```sql
CREATE TABLE chapters (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id       UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title           VARCHAR(200) NOT NULL,
    description     TEXT,
    sort_order      INTEGER NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_chapters_course_id ON chapters(course_id);

COMMENT ON TABLE chapters IS '课程章节表';
```

#### 4.6 contents (学习内容)

```sql
CREATE TABLE contents (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chapter_id          UUID NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    title               VARCHAR(200) NOT NULL,
    sort_order          INTEGER NOT NULL,
    content_format      VARCHAR(20) NOT NULL,
    content_body        TEXT,
    media_url           VARCHAR(500),
    duration_seconds    INTEGER,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_contents_chapter_id ON contents(chapter_id);

COMMENT ON TABLE contents IS '学习内容表';
COMMENT ON COLUMN contents.content_format IS 'text/video/image/pdf/checklist';
```

---

### 5. 学习进度模块

#### 5.1 enrollments (学习报名)

```sql
CREATE TABLE enrollments (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    course_id           UUID NOT NULL REFERENCES courses(id),
    assigned_by         UUID REFERENCES users(id),
    enrollment_type     VARCHAR(20) NOT NULL,
    due_date            DATE,
    status              VARCHAR(20) DEFAULT 'enrolled',
    enrolled_at         TIMESTAMPTZ DEFAULT NOW(),
    started_at          TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, course_id)
);

CREATE INDEX idx_enrollments_user_id ON enrollments(user_id);
CREATE INDEX idx_enrollments_course_id ON enrollments(course_id);
CREATE INDEX idx_enrollments_status ON enrollments(status);

COMMENT ON TABLE enrollments IS '学习报名表';
COMMENT ON COLUMN enrollments.enrollment_type IS 'auto(系统自动)/manual(管理员分配)/self(自主报名)';
COMMENT ON COLUMN enrollments.status IS 'enrolled/in_progress/completed/expired';
```

#### 5.2 learning_progress (学习进度)

```sql
CREATE TABLE learning_progress (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    enrollment_id           UUID NOT NULL REFERENCES enrollments(id) ON DELETE CASCADE,
    content_id              UUID NOT NULL REFERENCES contents(id),
    status                  VARCHAR(20) DEFAULT 'not_started',
    progress_percent        INTEGER DEFAULT 0 CHECK (progress_percent >= 0 AND progress_percent <= 100),
    time_spent_seconds      INTEGER DEFAULT 0,
    started_at              TIMESTAMPTZ,
    completed_at            TIMESTAMPTZ,
    last_accessed_at        TIMESTAMPTZ,
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(enrollment_id, content_id)
);

CREATE INDEX idx_learning_progress_enrollment_id ON learning_progress(enrollment_id);
CREATE INDEX idx_learning_progress_status ON learning_progress(status);

COMMENT ON TABLE learning_progress IS '学习进度表(内容级别)';
COMMENT ON COLUMN learning_progress.status IS 'not_started/in_progress/completed';
```

---

### 6. 考试模块

#### 6.1 exams (考试)

```sql
CREATE TABLE exams (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    course_id               UUID NOT NULL REFERENCES courses(id),
    title                   VARCHAR(200) NOT NULL,
    description             TEXT,
    time_limit_minutes      INTEGER,
    passing_score           INTEGER NOT NULL,
    max_attempts            INTEGER DEFAULT 3,
    shuffle_questions       BOOLEAN DEFAULT TRUE,
    show_answer_after       BOOLEAN DEFAULT TRUE,
    status                  VARCHAR(20) DEFAULT 'active',
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_exams_course_id ON exams(course_id);
CREATE INDEX idx_exams_status ON exams(status);

COMMENT ON TABLE exams IS '考试表';
COMMENT ON COLUMN exams.status IS 'draft/active/archived';
COMMENT ON COLUMN exams.show_answer_after IS '提交后是否显示答案';
```

#### 6.2 questions (题目)

```sql
CREATE TABLE questions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exam_id             UUID NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
    question_type       VARCHAR(20) NOT NULL,
    question_text       TEXT NOT NULL,
    options             JSONB,
    correct_answer      TEXT NOT NULL,
    score               INTEGER NOT NULL DEFAULT 1,
    explanation         TEXT,
    sort_order          INTEGER,
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_questions_exam_id ON questions(exam_id);

COMMENT ON TABLE questions IS '考试题目表';
COMMENT ON COLUMN questions.question_type IS 'single(单选)/multi(多选)/true_false(判断)/fill(填空)';
COMMENT ON COLUMN questions.options IS 'JSON数组，如 [{"key":"A","text":"选项A"},...]';
COMMENT ON COLUMN questions.correct_answer IS '正确答案，多选用逗号分隔';
```

#### 6.3 exam_attempts (考试尝试)

```sql
CREATE TABLE exam_attempts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    enrollment_id       UUID NOT NULL REFERENCES enrollments(id),
    exam_id             UUID NOT NULL REFERENCES exams(id),
    attempt_number      INTEGER NOT NULL,
    score               DECIMAL(5,2),
    total_score         DECIMAL(5,2),
    is_passed           BOOLEAN,
    started_at          TIMESTAMPTZ NOT NULL,
    submitted_at        TIMESTAMPTZ,
    time_spent_seconds  INTEGER,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_exam_attempts_enrollment_id ON exam_attempts(enrollment_id);
CREATE INDEX idx_exam_attempts_exam_id ON exam_attempts(exam_id);

COMMENT ON TABLE exam_attempts IS '考试尝试记录表';
```

#### 6.4 exam_answers (答题记录)

```sql
CREATE TABLE exam_answers (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id          UUID NOT NULL REFERENCES exam_attempts(id) ON DELETE CASCADE,
    question_id         UUID NOT NULL REFERENCES questions(id),
    answer_given        TEXT,
    is_correct          BOOLEAN,
    score_earned        DECIMAL(5,2),
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_exam_answers_attempt_id ON exam_answers(attempt_id);
CREATE INDEX idx_exam_answers_question_id ON exam_answers(question_id);

COMMENT ON TABLE exam_answers IS '答题记录表';
```

---

## 索引策略

### 主要查询场景优化

| 查询场景 | 相关索引 |
|---------|---------|
| 按品牌查询门店 | `idx_stores_brand_id` |
| 按门店查询员工 | `idx_user_assignments_store_id` |
| 查询当前任职员工 | `idx_user_assignments_is_current` (部分索引) |
| 按状态筛选课程 | `idx_courses_status` |
| 按用户查询报名 | `idx_enrollments_user_id` |
| 按课程查询报名 | `idx_enrollments_course_id` |

---

## 3NF 合规性说明

本设计严格遵循第三范式(3NF):

1. **1NF**: 所有字段都是原子值，无重复组
2. **2NF**: 所有非主键字段完全依赖于整个主键
3. **3NF**: 消除传递依赖

### 关键设计决策

| 场景 | 设计 | 说明 |
|------|------|------|
| 品牌名称 | 不在门店表冗余 | 通过外键关联获取 |
| 职级薪资 | 不在员工表冗余 | 通过 job_levels 表定义 |
| 员工当前门店 | user_assignments.is_current | 避免冗余存储，保留调岗历史 |
| 内容分类 | 独立 scope/type 表 | 避免枚举值硬编码 |

---

## 数据迁移脚本位置

```
migrations/
├── versions/
│   ├── 001_create_companies.py
│   ├── 002_create_brands_stores.py
│   ├── 003_create_job_system.py
│   ├── 004_create_users_auth.py
│   ├── 005_create_courses.py
│   ├── 006_create_learning.py
│   └── 007_create_exams.py
└── env.py
```
