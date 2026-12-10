"""请求 / 响应模型。

响应模型只覆盖"结构固定"的部分；目标定义页的聚合视图字段多且互相引用，
在 services/target_view.py 里组装成 dict，前端 src/api/types.ts 里有一份对应类型。
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------- 认证 ----------


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    display_name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- 平台 ----------


class PlatformCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    description: str = ""
    sort_order: int = 0


class PlatformUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    description: Optional[str] = None
    sort_order: Optional[int] = None


class PlatformOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    sort_order: int
    project_count: int = 0


# ---------- 项目 ----------


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: str = ""
    platform_id: Optional[int] = None
    curb_mass: Optional[float] = Field(default=None, ge=0)
    wheelbase: Optional[float] = Field(default=None, ge=0)


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    description: Optional[str] = None
    platform_id: Optional[int] = None
    curb_mass: Optional[float] = Field(default=None, ge=0)
    wheelbase: Optional[float] = Field(default=None, ge=0)


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str
    owner_id: int
    owner_name: str
    platform_id: Optional[int]
    platform_name: Optional[str]
    curb_mass: Optional[float]
    wheelbase: Optional[float]
    sub_project_count: int
    can_edit: bool
    updated_at: datetime


# ---------- 子项目 ----------


class SubProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    front_suspension: str = ""
    rear_suspension: str = ""
    n_node_date: Optional[date] = None
    n_node_na: bool = False
    b_node_date: Optional[date] = None
    b_node_na: bool = False
    sort_order: int = 0


class SubProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    front_suspension: Optional[str] = None
    rear_suspension: Optional[str] = None
    n_node_date: Optional[date] = None
    n_node_na: Optional[bool] = None
    b_node_date: Optional[date] = None
    b_node_na: Optional[bool] = None
    sort_order: Optional[int] = None


class SubProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    front_suspension: str
    rear_suspension: str
    n_node_date: Optional[date]
    n_node_na: bool
    b_node_date: Optional[date]
    b_node_na: bool
    sort_order: int
    has_target: bool


# ---------- 目标定义 ----------


class CompetitorRef(BaseModel):
    project_id: int
    sub_project_id: int


class DamperRow(BaseModel):
    position: Literal["front", "rear"] = "front"
    speed: Optional[float] = None
    force: Optional[float] = None


class TargetPayload(BaseModel):
    cg_height: Optional[float] = None
    modes: list[str] = Field(default_factory=list)
    competitors: list[CompetitorRef] = Field(default_factory=list)
    # {metric_code: {mode: value}}
    objective: dict[str, dict[str, Optional[float]]] = Field(default_factory=dict)
    # {metric_code: {"front": value, "rear": value}}
    component: dict[str, dict[str, Optional[float]]] = Field(default_factory=dict)
    damper: list[DamperRow] = Field(default_factory=list)


class PlatformTargetPayload(BaseModel):
    cg_height: Optional[float] = None
    modes: list[str] = Field(default_factory=list)
    objective: dict[str, dict[str, Optional[float]]] = Field(default_factory=dict)
    component: dict[str, dict[str, Optional[float]]] = Field(default_factory=dict)


# ---------- 字典 ----------


class MetricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str
    unit: str
    page_code: str
    sort_order: int


class MetaOut(BaseModel):
    modes: list[str]
    objective_metrics: list[MetricOut]
    component_metrics: list[MetricOut]
    component_positions: list[str]
