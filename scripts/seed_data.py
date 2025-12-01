"""Seed script to initialize basic data."""

import asyncio
import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

from app.config.settings import settings
from app.core.security import get_password_hash


async def seed_database():
    """Seed the database with initial data."""
    engine = create_async_engine(settings.database_url, echo=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Import models here to avoid circular imports
        from app.models.organization import Company, Brand, Store
        from app.models.job import JobLevel, JobCategory, Position
        from app.models.user import User, Role, Permission, UserRole, UserAssignment

        # Check if data already exists
        existing = await session.execute(select(Company))
        if existing.scalar_one_or_none():
            print("Database already seeded, skipping...")
            return

        # 1. Create job levels (INTERN -> L5+)
        job_levels = [
            {"name": "实习期", "code": "INTERN", "rank": 0, "min_months_required": 0, "description": "新员工实习期"},
            {"name": "一级员工", "code": "L1", "rank": 1, "min_months_required": 2, "description": "实习期通过后"},
            {"name": "二级员工", "code": "L2", "rank": 2, "min_months_required": 6, "description": "L1晋升，可担任师傅"},
            {"name": "三级员工", "code": "L3", "rank": 3, "min_months_required": 12, "description": "资深员工"},
            {"name": "四级员工", "code": "L4", "rank": 4, "min_months_required": 18, "description": "店长/主管级别"},
            {"name": "五级员工", "code": "L5", "rank": 5, "min_months_required": 24, "description": "区域管理"},
            {"name": "五级+员工", "code": "L5+", "rank": 6, "min_months_required": 36, "description": "高级管理"},
        ]

        level_ids = {}
        for level_data in job_levels:
            level = JobLevel(id=uuid.uuid4(), **level_data)
            session.add(level)
            level_ids[level_data["code"]] = level.id

        # 2. Create job categories
        job_categories = [
            {"name": "前厅", "code": "FOH", "description": "前厅服务岗位"},
            {"name": "后厨", "code": "BOH", "description": "后厨岗位"},
            {"name": "管理", "code": "MGT", "description": "管理岗位"},
        ]

        category_ids = {}
        for cat_data in job_categories:
            cat = JobCategory(id=uuid.uuid4(), **cat_data)
            session.add(cat)
            category_ids[cat_data["code"]] = cat.id

        # 3. Create roles
        roles_data = [
            {"name": "super_admin", "display_name": "超级管理员", "description": "系统最高权限"},
            {"name": "brand_admin", "display_name": "品牌管理员", "description": "品牌级别管理权限"},
            {"name": "store_manager", "display_name": "店长", "description": "门店管理权限"},
            {"name": "supervisor", "display_name": "主管", "description": "主管级权限"},
            {"name": "trainer", "display_name": "培训师傅", "description": "可带教新员工"},
            {"name": "employee", "display_name": "普通员工", "description": "基本员工权限"},
        ]

        role_ids = {}
        for role_data in roles_data:
            role = Role(id=uuid.uuid4(), **role_data)
            session.add(role)
            role_ids[role_data["name"]] = role.id

        # 4. Create permissions
        resources = ["brands", "stores", "users", "courses", "exams", "reports"]
        actions = ["create", "read", "update", "delete", "manage"]

        for resource in resources:
            for action in actions:
                perm = Permission(
                    id=uuid.uuid4(),
                    name=f"{resource}:{action}",
                    resource=resource,
                    action=action,
                    description=f"{action} permission for {resource}",
                )
                session.add(perm)

        # 5. Create company and brand
        company_id = uuid.uuid4()
        company = Company(
            id=company_id,
            name="智慧冰雪餐饮集团",
            code="SMARTICE",
            status="active",
        )
        session.add(company)

        brand_id = uuid.uuid4()
        brand = Brand(
            id=brand_id,
            company_id=company_id,
            name="智慧冰雪火锅",
            code="SMARTICE-HP",
            description="智慧冰雪旗下火锅品牌",
            status="active",
        )
        session.add(brand)

        # 6. Create sample store
        store_id = uuid.uuid4()
        store = Store(
            id=store_id,
            brand_id=brand_id,
            name="旗舰店",
            code="STORE-001",
            address="示例地址",
            status="active",
        )
        session.add(store)

        # 7. Create positions
        positions_data = [
            {"name": "服务员", "code": "WAITER", "job_level_id": level_ids["INTERN"], "job_category_id": category_ids["FOH"]},
            {"name": "领班", "code": "CAPTAIN", "job_level_id": level_ids["L2"], "job_category_id": category_ids["FOH"]},
            {"name": "厨师", "code": "CHEF", "job_level_id": level_ids["INTERN"], "job_category_id": category_ids["BOH"]},
            {"name": "厨师长", "code": "HEAD_CHEF", "job_level_id": level_ids["L3"], "job_category_id": category_ids["BOH"]},
            {"name": "店长", "code": "MANAGER", "job_level_id": level_ids["L4"], "job_category_id": category_ids["MGT"]},
        ]

        position_ids = {}
        for pos_data in positions_data:
            pos = Position(
                id=uuid.uuid4(),
                brand_id=brand_id,
                **pos_data,
                status="active",
            )
            session.add(pos)
            position_ids[pos_data["code"]] = pos.id

        # 8. Create super admin user
        admin_id = uuid.uuid4()
        admin_user = User(
            id=admin_id,
            username="admin",
            password_hash=get_password_hash("admin123"),
            name="系统管理员",
            phone="13800000000",
            status="active",
        )
        session.add(admin_user)

        # Assign super_admin role
        admin_role = UserRole(user_id=admin_id, role_id=role_ids["super_admin"])
        session.add(admin_role)

        # Assign to store
        admin_assignment = UserAssignment(
            id=uuid.uuid4(),
            user_id=admin_id,
            store_id=store_id,
            position_id=position_ids["MANAGER"],
            is_primary=True,
        )
        session.add(admin_assignment)

        await session.commit()
        print("Database seeded successfully!")
        print(f"Admin user created: username=admin, password=admin123")


if __name__ == "__main__":
    asyncio.run(seed_database())
