"""主项目：左侧菜单列全部项目，只有创建者能改。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import (
    ensure_project_editable,
    get_current_user,
    load_platform,
    load_project,
)
from ..models import OWNER_PROJECT, OWNER_SUB_PROJECT, Project, SubProject, User
from ..schemas import ProjectCreate, ProjectOut, ProjectUpdate, SubProjectCreate, SubProjectOut
from ..services.pages import purge_page_data
from ..services.serializers import project_out, sub_project_out

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _sub_counts(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(SubProject.project_id, func.count(SubProject.id)).group_by(
            SubProject.project_id
        )
    ).all()
    return {pid: cnt for pid, cnt in rows}


@router.get("", response_model=list[ProjectOut])
def list_projects(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[ProjectOut]:
    """返回数据库里的全部项目 —— 别人的项目也能看到，但 can_edit=false。"""
    projects = (
        db.scalars(
            select(Project)
            .options(joinedload(Project.owner), joinedload(Project.platform))
            .order_by(Project.updated_at.desc(), Project.id.desc())
        )
        .unique()
        .all()
    )
    counts = _sub_counts(db)
    return [project_out(p, user, counts.get(p.id, 0)) for p in projects]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    if payload.platform_id is not None:
        load_platform(db, payload.platform_id)
    project = Project(
        name=payload.name.strip(),
        description=payload.description or "",
        owner_id=user.id,
        platform_id=payload.platform_id,
        curb_mass=payload.curb_mass,
        wheelbase=payload.wheelbase,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project_out(project, user, 0)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ProjectOut:
    project = load_project(db, project_id)
    count = db.scalar(
        select(func.count(SubProject.id)).where(SubProject.project_id == project_id)
    )
    return project_out(project, user, count or 0)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectOut:
    project = load_project(db, project_id)
    ensure_project_editable(project, user)

    data = payload.model_dump(exclude_unset=True)
    if "platform_id" in data and data["platform_id"] is not None:
        load_platform(db, data["platform_id"])
    for field in ("name", "description", "platform_id", "curb_mass", "wheelbase"):
        if field in data:
            value = data[field]
            if field == "name" and value is not None:
                value = value.strip()
            setattr(project, field, value)

    db.commit()
    db.refresh(project)
    count = db.scalar(
        select(func.count(SubProject.id)).where(SubProject.project_id == project_id)
    )
    return project_out(project, user, count or 0)


@router.delete("/{project_id}")
def delete_project(
    project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict[str, Any]:
    project = load_project(db, project_id)
    ensure_project_editable(project, user)

    sub_ids = [
        sid
        for sid in db.scalars(
            select(SubProject.id).where(SubProject.project_id == project_id)
        ).all()
    ]
    purge_page_data(db, OWNER_SUB_PROJECT, sub_ids)
    purge_page_data(db, OWNER_PROJECT, [project_id])
    db.delete(project)  # 子项目靠 cascade 一起删
    db.commit()
    return {"deleted": project_id}


# ---------- 子项目 ----------


@router.get("/{project_id}/sub-projects", response_model=list[SubProjectOut])
def list_sub_projects(
    project_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> list[SubProjectOut]:
    load_project(db, project_id)
    subs = db.scalars(
        select(SubProject)
        .where(SubProject.project_id == project_id)
        .order_by(SubProject.sort_order, SubProject.id)
    ).all()
    return [sub_project_out(s) for s in subs]


@router.post(
    "/{project_id}/sub-projects",
    response_model=SubProjectOut,
    status_code=status.HTTP_201_CREATED,
)
def create_sub_project(
    project_id: int,
    payload: SubProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SubProjectOut:
    project = load_project(db, project_id)
    ensure_project_editable(project, user)

    sub = SubProject(
        project_id=project_id,
        name=payload.name.strip(),
        front_suspension=payload.front_suspension or "",
        rear_suspension=payload.rear_suspension or "",
        n_node_date=payload.n_node_date,
        n_node_na=payload.n_node_na and payload.n_node_date is None,
        b_node_date=payload.b_node_date,
        b_node_na=payload.b_node_na and payload.b_node_date is None,
        sort_order=payload.sort_order,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub_project_out(sub)
