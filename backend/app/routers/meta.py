"""字典接口：模式选项与指标定义。

前端不硬编码指标名和模式，全从这里取 —— 加指标只插一行数据。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..catalog import COMPONENT_POSITIONS, MODES, PAGE_COMPONENT, PAGE_OBJECTIVE
from ..database import get_db
from ..deps import get_current_user
from ..models import MetricDef, User
from ..schemas import MetaOut, MetricOut

router = APIRouter(prefix="/api/meta", tags=["meta"])


@router.get("", response_model=MetaOut)
def get_meta(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> MetaOut:
    rows = list(
        db.scalars(
            select(MetricDef)
            .where(MetricDef.is_active.is_(True))
            .order_by(MetricDef.sort_order, MetricDef.id)
        ).all()
    )
    return MetaOut(
        modes=list(MODES),
        objective_metrics=[
            MetricOut.model_validate(m) for m in rows if m.page_code == PAGE_OBJECTIVE
        ],
        component_metrics=[
            MetricOut.model_validate(m) for m in rows if m.page_code == PAGE_COMPONENT
        ],
        component_positions=list(COMPONENT_POSITIONS),
    )
