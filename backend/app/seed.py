"""初始化数据。

只在库里没有用户时执行，重复启动不会覆盖已有数据。
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import select

from .catalog import DEFAULT_METRICS
from .database import SessionLocal
from .models import (
    OWNER_PLATFORM,
    OWNER_SUB_PROJECT,
    PAGE_PLATFORM_TARGET,
    PAGE_TARGET_DEF,
    MetricDef,
    PageData,
    Platform,
    Project,
    SubProject,
    User,
)
from .security import hash_password

DEMO_PASSWORD = "123456"

USERS = [
    ("admin", "管理员"),
    ("zhangsan", "张三"),
    ("lisi", "李四"),
]


def _ensure_metrics(db) -> None:
    existing = {
        (m.page_code, m.code) for m in db.scalars(select(MetricDef)).all()
    }
    for page_code, code, name, unit, order in DEFAULT_METRICS:
        if (page_code, code) in existing:
            continue
        db.add(
            MetricDef(
                page_code=page_code,
                code=code,
                name=name,
                unit=unit,
                sort_order=order,
            )
        )
    db.flush()


def _page(db, owner_type: str, owner_id: int, page_code: str, data: dict, user_id: int) -> None:
    db.add(
        PageData(
            owner_type=owner_type,
            owner_id=owner_id,
            page_code=page_code,
            version=1,
            data=data,
            updated_by=user_id,
        )
    )


def seed_if_empty() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(User.id).limit(1)) is not None:
            return

        _ensure_metrics(db)

        users = {}
        for username, display in USERS:
            user = User(
                username=username,
                display_name=display,
                password_hash=hash_password(DEMO_PASSWORD),
            )
            db.add(user)
            users[username] = user
        db.flush()

        admin_id = users["admin"].id

        p1 = Platform(name="P1", description="前置前驱平台", sort_order=10)
        p2 = Platform(name="P2", description="后置后驱平台", sort_order=20)
        db.add_all([p1, p2])
        db.flush()

        _page(
            db,
            OWNER_PLATFORM,
            p1.id,
            PAGE_PLATFORM_TARGET,
            {
                "cg_height": 0.52,
                "modes": ["标准", "运动", "舒适"],
                "objective": {
                    "response_time": {"标准": 0.32, "运动": 0.29, "舒适": 0.38},
                    "understeer_gradient": {"标准": 2.6, "运动": 2.9, "舒适": 2.3},
                    "vdv": {"标准": 0.55, "运动": 0.62, "舒适": 0.45},
                },
                "component": {
                    "spring": {"front": 28.0, "rear": 32.0},
                    "stabilizer_bar": {"front": 22.0, "rear": 16.0},
                },
            },
            admin_id,
        )
        _page(
            db,
            OWNER_PLATFORM,
            p2.id,
            PAGE_PLATFORM_TARGET,
            {
                "cg_height": 0.56,
                "modes": ["标准", "运动"],
                "objective": {
                    "response_time": {"标准": 0.35, "运动": 0.31},
                    "understeer_gradient": {"标准": 2.8, "运动": 3.1},
                    "vdv": {"标准": 0.58, "运动": 0.66},
                },
                "component": {
                    "spring": {"front": 30.0, "rear": 34.0},
                    "stabilizer_bar": {"front": 24.0, "rear": 18.0},
                },
            },
            admin_id,
        )

        # ---- 两个"竞品车"项目：本身就是普通项目，只是会被别人引用 ----
        bench_b = Project(
            name="竞品车-某B级SUV",
            description="对标车，数据已录入",
            owner_id=users["lisi"].id,
            platform_id=p1.id,
            curb_mass=1780.0,
            wheelbase=2820.0,
        )
        bench_c = Project(
            name="竞品车-某C级轿车",
            description="对标车，数据已录入",
            owner_id=users["lisi"].id,
            platform_id=p1.id,
            curb_mass=1820.0,
            wheelbase=2900.0,
        )
        db.add_all([bench_b, bench_c])
        db.flush()

        bench_b_sub = SubProject(
            project_id=bench_b.id,
            name="标准版",
            front_suspension="麦弗逊",
            rear_suspension="多连杆",
            n_node_date=date(2025, 6, 1),
            b_node_na=True,
        )
        bench_c_sub = SubProject(
            project_id=bench_c.id,
            name="标准版",
            front_suspension="双叉臂",
            rear_suspension="多连杆",
            n_node_date=date(2025, 9, 1),
            b_node_na=True,
        )
        db.add_all([bench_b_sub, bench_c_sub])
        db.flush()

        _page(
            db,
            OWNER_SUB_PROJECT,
            bench_b_sub.id,
            PAGE_TARGET_DEF,
            {
                "cg_height": 0.55,
                "modes": ["标准", "运动"],
                "competitors": [],
                "objective": {
                    "response_time": {"标准": 0.34, "运动": 0.30},
                    "understeer_gradient": {"标准": 2.7, "运动": 3.0},
                    "vdv": {"标准": 0.60, "运动": 0.68},
                },
                "component": {
                    "spring": {"front": 29.0, "rear": 33.0},
                    "stabilizer_bar": {"front": 23.0, "rear": 17.0},
                },
                "damper": [],
            },
            users["lisi"].id,
        )
        _page(
            db,
            OWNER_SUB_PROJECT,
            bench_c_sub.id,
            PAGE_TARGET_DEF,
            {
                "cg_height": 0.53,
                "modes": ["标准"],
                "competitors": [],
                "objective": {
                    "response_time": {"标准": 0.36},
                    "understeer_gradient": {"标准": 2.5},
                    "vdv": {"标准": 0.52},
                },
                "component": {
                    "spring": {"front": 26.0, "rear": 30.0},
                    "stabilizer_bar": {"front": 20.0, "rear": 15.0},
                },
                "damper": [],
            },
            users["lisi"].id,
        )

        # ---- 张三的 A 项目 ----
        project_a = Project(
            name="A项目",
            description="示例项目：一个已排期子项目 + 一个未排期子项目",
            owner_id=users["zhangsan"].id,
            platform_id=p2.id,
            curb_mass=1850.0,
            wheelbase=2850.0,
        )
        db.add(project_a)
        db.flush()

        sub_a1 = SubProject(
            project_id=project_a.id,
            name="A-前悬架优化",
            front_suspension="麦弗逊",
            rear_suspension="多连杆",
            n_node_date=date(2026, 3, 15),
            b_node_na=True,
            sort_order=10,
        )
        sub_a2 = SubProject(
            project_id=project_a.id,
            name="A-空悬版",
            front_suspension="双叉臂",
            rear_suspension="多连杆",
            n_node_na=True,
            b_node_na=True,
            sort_order=20,
        )
        db.add_all([sub_a1, sub_a2])
        db.flush()

        _page(
            db,
            OWNER_SUB_PROJECT,
            sub_a1.id,
            PAGE_TARGET_DEF,
            {
                "cg_height": 0.54,
                "modes": ["标准", "运动"],
                "competitors": [
                    {"project_id": bench_b.id, "sub_project_id": bench_b_sub.id},
                    {"project_id": bench_c.id, "sub_project_id": bench_c_sub.id},
                ],
                "objective": {
                    "response_time": {"标准": 0.33, "运动": 0.29},
                    "understeer_gradient": {"标准": 2.75, "运动": 3.05},
                    "vdv": {"标准": 0.57, "运动": 0.64},
                },
                "component": {
                    "spring": {"front": 29.0, "rear": 33.0},
                    "stabilizer_bar": {"front": 23.0, "rear": 17.0},
                },
                "damper": [
                    {"position": "front", "speed": 0.05, "force": 320.0},
                    {"position": "front", "speed": 0.13, "force": 780.0},
                    {"position": "front", "speed": 0.26, "force": 1350.0},
                    {"position": "rear", "speed": 0.05, "force": 280.0},
                    {"position": "rear", "speed": 0.13, "force": 690.0},
                    {"position": "rear", "speed": 0.26, "force": 1180.0},
                ],
            },
            users["zhangsan"].id,
        )

        db.commit()
    finally:
        db.close()
