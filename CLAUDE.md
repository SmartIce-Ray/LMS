# SmartIce LMS - 多品牌连锁培训管理系统

## 项目概述

多品牌连锁餐饮企业学习培训管理系统，支持组织架构管理、课程管理、学习进度追踪和在线考试。

## 技术栈

| 组件 | 技术选型 |
|------|----------|
| 后端框架 | Python 3.11+ / FastAPI |
| 数据库 | PostgreSQL 15+ |
| ORM | SQLAlchemy 2.0 (异步) |
| 认证 | JWT Token |
| 迁移工具 | Alembic |

## 核心业务规则

- **组织层级**: 企业 → 品牌 → 门店
- **职级体系**: INTERN → L1 → L2 → L3 → L4 → L5 → L5+
- **岗位分类**: 前厅(FOH) / 后厨(BOH)
- **内容作用域**: GLOBAL / BRAND / STORE
- **权限模型**: RBAC (super_admin / brand_admin / store_manager / trainer / employee)

## 文档索引

| 文档 | 说明 |
|------|------|
| docs/DATABASE.md | 完整数据库Schema设计(3NF)、ER图、初始数据 |
| docs/ARCHITECTURE.md | 项目结构与开发规范 |
| docs/ROADMAP.md | 开发路线图与进度 |
| knowlege/ | 业务知识库(岗位标准、企业价值观、工作流程) |

## 项目结构

```
SmartIce LMS/
├── app/
│   ├── api/
│   │   ├── deps.py              # 依赖注入
│   │   └── v1/
│   │       ├── endpoints/       # API端点
│   │       └── router.py        # 路由聚合
│   ├── config/
│   │   ├── settings.py          # 配置
│   │   └── database.py          # 数据库连接
│   ├── core/
│   │   ├── security.py          # JWT/密码
│   │   └── exceptions.py        # 自定义异常
│   ├── models/                  # 数据库模型(30+表)
│   ├── schemas/                 # Pydantic模型
│   └── main.py                  # FastAPI入口
├── alembic/                     # 数据库迁移
├── scripts/
│   └── seed_data.py             # 初始数据脚本
├── docs/                        # 项目文档
├── knowlege/                    # 业务知识库
└── pyproject.toml               # 依赖管理
```

## 快速启动

```bash
# 1. 安装依赖
poetry install

# 2. 复制环境变量
cp .env.example .env

# 3. 运行数据库迁移
alembic upgrade head

# 4. 初始化种子数据
python scripts/seed_data.py

# 5. 启动服务
uvicorn app.main:app --reload
```

## 默认管理员账号

- 用户名: `admin`
- 密码: `admin123`
