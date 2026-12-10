"""平台：可增删改名，每个平台带一份目标值（JSON 快照）。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..catalog import MODES
from ..database import get_db
from ..deps import (
    ensure_platform_editable,
    get_current_user,
    get_page_data,
    load_platform,
    upsert_page_data,
)
from ..models import OWNER_PLATFORM, PAGE_PLATFORM_TARGET, Platform, Project, User
from ..schemas import PlatformCreate, PlatformOut, PlatformTargetPayload, PlatformUpdate
from ..services.pages import purge_page_data
from ..services.serializers import platform_out
from ..services.target_view import ordered_modes

router = APIRouter(prefix="/api/platforms", tags=["platforms"])


def _counts(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(Project.platform_id, func.count(Project.id)).group_by(Project.platform_id)
    ).all()
    return {pid: cnt for pid, cnt in rows if pid is not None}


@router.get("", response_model=list[PlatformOut])
def list_platforms(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> list[PlatformOut]:
    platforms = db.scalars(
        select(Platform).order_by(Platform.sort_order, Platform.id)
    ).all()
    counts = _counts(db)
    return [platform_out(p, counts.get(p.id, 0)) for p in platforms]


@router.post("", response_model=PlatformOut, status_code=status.HTTP_201_CREATED)
def create_platform(
    payload: PlatformCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PlatformOut:
    ensure_platform_editable(user)
    platform = Platform(
        name=payload.name.strip(),
        description=payload.description or "",
        sort_order=payload.sort_order,
    )
    db.add(platform)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "平台名称已存在")
    db.refresh(platform)
    return platform_out(platform, 0)


@router.patch("/{platform_id}", response_model=PlatformOut)
def update_platform(
    platform_id: int,
    payload: PlatformUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PlatformOut:
    ensure_platform_editable(user)
    platform = load_platform(db, platform_id)
    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        platform.name = data["name"].strip()
    if "description" in data and data["description"] is not None:
        platform.description = data["description"]
    if "sort_order" in data and data["sort_order"] is not None:
        platform.sort_order = data["sort_order"]
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "平台名称已存在")
    db.refresh(platform)
    return platform_out(platform, _counts(db).get(platform.id, 0))


@router.delete("/{platform_id}")
def delete_platform(
    platform_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    ensure_platform_editable(user)
    platform = load_platform(db, platform_id)
    attached = db.scalar(
        select(func.count(Project.id)).where(Project.platform_id == platform_id)
    )
    purge_page_data(db, OWNER_PLATFORM, [platform_id])
    db.delete(platform)
    db.commit()
    # 引用它的项目通过 ondelete SET NULL 变成"未选平台"
    return {"deleted": platform_id, "detached_projects": attached or 0}


# ---------- 平台目标值 ----------


@router.get("/{platform_id}/target")
def get_platform_target(
    platform_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict[str, Any]:
    platform = load_platform(db, platform_id)
    row = get_page_data(db, OWNER_PLATFORM, platform.id, PAGE_PLATFORM_TARGET)
    data = row.data if row else {}
    modes = ordered_modes(data.get("modes"))
    return {
        "platform_id": platform.id,
        "platform_name": platform.name,
        "cg_height": data.get("cg_height"),
        "modes": modes,
        "column_modes": modes or list(MODES),
        "objective": data.get("objective") or {},
        "component": data.get("component") or {},
        "updated_at": row.updated_at.isoformat() if row else None,
    }


@router.put("/{platform_id}/target")
def save_platform_target(
    platform_id: int,
    payload: PlatformTargetPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    ensure_platform_editable(user)
    platform = load_platform(db, platform_id)
    data = {
        "cg_height": payload.cg_height,
        "modes": ordered_modes(payload.modes),
        "objective": payload.objective,
        "component": payload.component,
    }
    row = upsert_page_data(
        db, OWNER_PLATFORM, platform.id, PAGE_PLATFORM_TARGET, data, user
    )
    db.commit()
    return {"platform_id": platform.id, "updated_at": row.updated_at.isoformat()}
