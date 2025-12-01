# SmartIce LMS 架构设计文档

## 项目目录结构

```
smartice-lms/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI 应用入口
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py             # 配置管理 (pydantic-settings)
│   │   └── database.py             # 数据库连接配置
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                 # 公共依赖注入
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py           # v1 路由聚合
│   │       └── endpoints/
│   │           ├── auth.py         # 认证
│   │           ├── brands.py       # 品牌管理
│   │           ├── stores.py       # 门店管理
│   │           ├── users.py        # 用户管理
│   │           ├── courses.py      # 课程管理
│   │           ├── learning.py     # 学习记录
│   │           └── exams.py        # 考试管理
│   ├── core/
│   │   ├── __init__.py
│   │   ├── security.py             # JWT、密码哈希
│   │   ├── permissions.py          # RBAC 权限检查
│   │   └── exceptions.py           # 自定义异常
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py                 # SQLAlchemy Base
│   │   ├── organization.py         # 企业、品牌、门店
│   │   ├── user.py                 # 用户、角色、权限
│   │   ├── course.py               # 课程、章节、内容
│   │   ├── learning.py             # 学习进度
│   │   └── exam.py                 # 考试相关
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py               # 通用Schema(分页、响应)
│   │   ├── auth.py
│   │   ├── organization.py
│   │   ├── user.py
│   │   ├── course.py
│   │   └── exam.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── course_service.py
│   │   └── learning_service.py
│   └── repositories/
│       ├── __init__.py
│       ├── base.py                 # 基础Repository
│       └── ...
├── migrations/                      # Alembic迁移
│   ├── versions/
│   ├── env.py
│   └── alembic.ini
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   └── integration/
├── scripts/
│   ├── init_db.py                  # 数据库初始化
│   └── seed_data.py                # 种子数据
├── .env.example
├── pyproject.toml
├── CLAUDE.md
└── docs/
```

---

## 分层架构

```
┌─────────────────────────────────────────────────────────────┐
│                    API Layer (FastAPI Routers)               │
│  auth  │  brands  │  stores  │  users  │  courses  │  exams │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                   Service Layer (Business Logic)             │
│   AuthService  │  UserService  │  CourseService  │  ...     │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                  Repository Layer (Data Access)              │
│   UserRepo  │  CourseRepo  │  EnrollmentRepo  │  ...        │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                   Model Layer (SQLAlchemy ORM)               │
│                        PostgreSQL                            │
└─────────────────────────────────────────────────────────────┘
```

---

## 开发规范

### 数据库设计
- 严格遵循 **3NF**（第三范式）
- 主键使用 **UUID**
- 时间字段使用 **TIMESTAMPTZ**
- 软删除通过 `status` 字段实现

### API设计
- 版本化: `/api/v1/...`
- RESTful 风格
- 统一响应格式:
```json
{
  "success": true,
  "data": {...},
  "message": "操作成功"
}
```

### 权限控制
- 基于 RBAC 模型
- Repository 层自动过滤品牌/门店数据
- 通过依赖注入检查权限

### 代码风格
- 使用 `black` 格式化
- 使用 `ruff` 检查
- 类型注解（Type Hints）

---

## 核心依赖

```toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.109.0"
uvicorn = {extras = ["standard"], version = "^0.27.0"}
sqlalchemy = {extras = ["asyncio"], version = "^2.0.25"}
asyncpg = "^0.29.0"
alembic = "^1.13.1"
pydantic = "^2.5.0"
pydantic-settings = "^2.1.0"
python-jose = {extras = ["cryptography"], version = "^3.3.0"}
passlib = {extras = ["bcrypt"], version = "^1.7.4"}
python-multipart = "^0.0.6"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.4"
pytest-asyncio = "^0.23.3"
black = "^24.1.0"
ruff = "^0.1.13"
mypy = "^1.8.0"
```

---

## 多品牌数据隔离

### 策略：行级隔离 + 上下文过滤

```python
# Repository 基类自动过滤
class BaseRepository:
    def __init__(self, db: Session, model: type, brand_id: UUID = None):
        self.db = db
        self.model = model
        self.brand_id = brand_id

    def _apply_brand_filter(self, query):
        if self.brand_id and hasattr(self.model, 'brand_id'):
            query = query.filter(self.model.brand_id == self.brand_id)
        return query

    def get_all(self, **filters):
        query = self.db.query(self.model)
        query = self._apply_brand_filter(query)
        return query.filter_by(**filters).all()
```

### 数据可见性规则

| 角色 | 品牌数据 | 门店数据 | 用户数据 |
|------|----------|----------|----------|
| super_admin | 全部 | 全部 | 全部 |
| brand_admin | 本品牌 | 本品牌全部 | 本品牌全部 |
| store_manager | 本品牌 | 本门店 | 本门店 |
| employee | 本品牌 | 本门店 | 仅自己 |
