"""依赖：当前用户、归属校验、页面数据读写。

权限规则很简单：**能看，不代表能改**。
所有写操作都过 ensure_*_editable，非创建者一律 403 —— 前端禁用只是体验，
真正的门禁在后端。
"""

from __future__ import annotations

from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import PageData, Platform, Project, SubProject, User
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "未登录")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "登录已过期，请重新登录")
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "登录凭证无效")

    user = db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "用户不存在或已停用")
    return user


def ensure_project_editable(project: Project, user: User) -> None:
    if project.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "只有项目创建者可以修改该项目")


def ensure_platform_editable(user: User) -> None:
    """平台是全局主数据，本轮所有登录用户都可维护。

    后续接入"编辑权限"功能时，这里换成角色判断即可，调用方不用改。
    """
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "用户已停用")


def load_project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "项目不存在")
    return project


def load_sub_project(db: Session, sub_project_id: int) -> SubProject:
    sub = db.get(SubProject, sub_project_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "子项目不存在")
    return sub


def load_platform(db: Session, platform_id: int) -> Platform:
    platform = db.get(Platform, platform_id)
    if platform is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "平台不存在")
    return platform


def get_page_data(
    db: Session, owner_type: str, owner_id: int, page_code: str
) -> Optional[PageData]:
    """取该页面的当前版本（最大 version）。"""
    stmt = (
        select(PageData)
        .where(
            PageData.owner_type == owner_type,
            PageData.owner_id == owner_id,
            PageData.page_code == page_code,
        )
        .order_by(PageData.version.desc())
        .limit(1)
    )
    return db.scalars(stmt).first()


def upsert_page_data(
    db: Session,
    owner_type: str,
    owner_id: int,
    page_code: str,
    data: dict,
    user: User,
) -> PageData:
    """原地更新当前版本。升版功能上线后，这里改成"新增一行 version+1"。"""
    row = get_page_data(db, owner_type, owner_id, page_code)
    if row is None:
        row = PageData(
            owner_type=owner_type,
            owner_id=owner_id,
            page_code=page_code,
            version=1,
            data=data,
            updated_by=user.id,
        )
        db.add(row)
    else:
        row.data = data
        row.updated_by = user.id
    db.flush()
    return row
