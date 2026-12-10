"""数据模型。

设计原则：**骨架用真列，页面内容用 JSON 快照**。

- 需要筛选 / 排序 / 关联的字段（项目名、平台、质量、轴距、悬架类型、N/B 节点）
  一律建成真列，保证查询性能。
- 每个"页面"的表单内容整块存在 page_data.data 里。指标名、模式列、减震器行数
  都在 JSON 内部，加指标、加模式、加页面都不需要改表结构。
- page_data 带 version，为后续"页面升版"预留：升版时新增一行，取最大版本号即可。
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# SQLite 下是 TEXT(JSON)，PostgreSQL 下自动变 JSONB，可加 GIN 索引。
JSONType = JSON().with_variant(JSONB, "postgresql")

OWNER_PROJECT = "project"
OWNER_SUB_PROJECT = "sub_project"
OWNER_PLATFORM = "platform"

PAGE_PLATFORM_TARGET = "platform_target"
PAGE_TARGET_DEF = "target_def"


def utcnow() -> datetime:
    """SQLite 不存时区，统一用 naive UTC，换 PG 也不会串。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(64), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner")


class Platform(Base):
    """平台（P1 / P2 …），名字可改，可增删。"""

    __tablename__ = "platforms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    description: Mapped[str] = mapped_column(String(255), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    projects: Mapped[list["Project"]] = relationship(back_populates="platform")


class Project(Base):
    """主项目。开发策划页的字段直接落在真列上。"""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    platform_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("platforms.id", ondelete="SET NULL"), nullable=True, index=True
    )
    curb_mass: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # 整车质量 kg
    wheelbase: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # 轴距 mm
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    owner: Mapped["User"] = relationship(back_populates="projects")
    platform: Mapped[Optional["Platform"]] = relationship(back_populates="projects")
    sub_projects: Mapped[list["SubProject"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="SubProject.sort_order, SubProject.id",
    )


class SubProject(Base):
    """子项目。N/B 节点用「日期 + 无 标记」两个字段表达「填时间或者填无」。"""

    __tablename__ = "sub_projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(128))
    front_suspension: Mapped[str] = mapped_column(String(64), default="")
    rear_suspension: Mapped[str] = mapped_column(String(64), default="")
    n_node_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    n_node_na: Mapped[bool] = mapped_column(Boolean, default=False)
    b_node_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    b_node_na: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    project: Mapped["Project"] = relationship(back_populates="sub_projects")

    @property
    def has_target(self) -> bool:
        """N 或 B 任一个填了日期，才需要目标定义页。"""
        return self.n_node_date is not None or self.b_node_date is not None


class PageData(Base):
    """页面级 JSON 快照。owner_type + owner_id + page_code 定位一个页面的内容。"""

    __tablename__ = "page_data"
    __table_args__ = (
        UniqueConstraint(
            "owner_type", "owner_id", "page_code", "version", name="uq_page_data_owner_page_version"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_type: Mapped[str] = mapped_column(String(16), index=True)
    owner_id: Mapped[int] = mapped_column(Integer, index=True)
    page_code: Mapped[str] = mapped_column(String(32), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    data: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    updated_by: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class MetricDef(Base):
    """指标 / 零部件字典。

    加指标 = 插一行数据，不改表结构、不改代码。
    这不是"给每个指标配字段"，指标名始终是数据，不是列。
    """

    __tablename__ = "metric_defs"
    __table_args__ = (UniqueConstraint("page_code", "code", name="uq_metric_page_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    page_code: Mapped[str] = mapped_column(String(32), index=True)  # objective | component
    code: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(64))
    unit: Mapped[str] = mapped_column(String(32), default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
