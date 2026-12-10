"""子项目与目标定义页。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..catalog import COMPONENT_POSITIONS
from ..database import get_db
from ..deps import (
    ensure_project_editable,
    get_current_user,
    get_page_data,
    load_sub_project,
    upsert_page_data,
)
from ..models import OWNER_SUB_PROJECT, PAGE_TARGET_DEF, SubProject, User
from ..schemas import SubProjectOut, SubProjectUpdate, TargetPayload
from ..services.pages import purge_page_data
from ..services.serializers import sub_project_out
from ..services.target_view import build_target_view, ordered_modes

router = APIRouter(prefix="/api/sub-projects", tags=["sub-projects"])


@router.patch("/{sub_project_id}", response_model=SubProjectOut)
def update_sub_project(
    sub_project_id: int,
    payload: SubProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SubProjectOut:
    sub = load_sub_project(db, sub_project_id)
    ensure_project_editable(sub.project, user)

    data = payload.model_dump(exclude_unset=True)
    for field in (
        "name",
        "front_suspension",
        "rear_suspension",
        "n_node_date",
        "b_node_date",
        "sort_order",
    ):
        if field in data:
            value = data[field]
            if field == "name" and value is not None:
                value = value.strip()
            setattr(sub, field, value)

    # 「填时间或者填无」：有日期就以日期为准，"无"标记自动失效
    if "n_node_na" in data and data["n_node_na"] is not None:
        sub.n_node_na = data["n_node_na"]
    if "b_node_na" in data and data["b_node_na"] is not None:
        sub.b_node_na = data["b_node_na"]
    if sub.n_node_date is not None:
        sub.n_node_na = False
    if sub.b_node_date is not None:
        sub.b_node_na = False

    db.commit()
    db.refresh(sub)
    return sub_project_out(sub)


@router.delete("/{sub_project_id}")
def delete_sub_project(
    sub_project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    sub = load_sub_project(db, sub_project_id)
    ensure_project_editable(sub.project, user)
    purge_page_data(db, OWNER_SUB_PROJECT, [sub_project_id])
    db.delete(sub)
    db.commit()
    return {"deleted": sub_project_id}


# ---------- 目标定义页 ----------


@router.get("/{sub_project_id}/target-view")
def get_target_view(
    sub_project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """聚合视图：当前值 + 平台目标值 + 竞品值，一次取回。"""
    sub = load_sub_project(db, sub_project_id)
    return build_target_view(db, sub, user)


@router.get("/{sub_project_id}/target")
def get_target(
    sub_project_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    """原始保存值，便于前端做脏数据比对。"""
    sub = load_sub_project(db, sub_project_id)
    row = get_page_data(db, OWNER_SUB_PROJECT, sub.id, PAGE_TARGET_DEF)
    data = row.data if row else {}
    return {
        "sub_project_id": sub.id,
        "has_target": sub.has_target,
        "cg_height": data.get("cg_height"),
        "modes": ordered_modes(data.get("modes")),
        "competitors": data.get("competitors") or [],
        "objective": data.get("objective") or {},
        "component": data.get("component") or {},
        "damper": data.get("damper") or [],
        "updated_at": row.updated_at.isoformat() if row else None,
    }


@router.put("/{sub_project_id}/target")
def save_target(
    sub_project_id: int,
    payload: TargetPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    sub = load_sub_project(db, sub_project_id)
    ensure_project_editable(sub.project, user)

    competitors = []
    for ref in payload.competitors:
        if ref.sub_project_id == sub.id:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "不能把自己选为竞品车")
        target_sub = db.get(SubProject, ref.sub_project_id)
        if target_sub is None or target_sub.project_id != ref.project_id:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"竞品车引用无效：项目 {ref.project_id} 下没有子项目 {ref.sub_project_id}",
            )
        competitors.append(
            {"project_id": ref.project_id, "sub_project_id": ref.sub_project_id}
        )

    component = {
        code: {pos: values.get(pos) for pos in COMPONENT_POSITIONS}
        for code, values in payload.component.items()
    }

    data = {
        "cg_height": payload.cg_height,
        "modes": ordered_modes(payload.modes),
        "competitors": competitors,
        "objective": payload.objective,
        "component": component,
        "damper": [row.model_dump() for row in payload.damper],
    }
    row = upsert_page_data(db, OWNER_SUB_PROJECT, sub.id, PAGE_TARGET_DEF, data, user)
    db.commit()
    return {"sub_project_id": sub.id, "updated_at": row.updated_at.isoformat()}
