"""目标定义页的聚合视图。

一个接口把"当前项目值 + 平台目标值 + 竞品值 + 指标行定义"拼好，前端只负责渲染。
拼装逻辑集中在这里，前端不重复算，改口径只改一处。
"""

from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..catalog import COMPONENT_POSITIONS, MODES, PAGE_COMPONENT, PAGE_OBJECTIVE
from ..deps import get_page_data
from ..models import MetricDef, SubProject, User


def ordered_modes(raw: Any) -> list[str]:
    """按标准顺序过滤，去重，丢掉非法值。"""
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        if isinstance(item, str) and item in MODES and item not in out:
            out.append(item)
    return out


def _as_float(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _metric_values(block: Any, code: str, modes: list[str]) -> dict[str, Optional[float]]:
    row = block.get(code) if isinstance(block, dict) else None
    row = row if isinstance(row, dict) else {}
    return {mode: _as_float(row.get(mode)) for mode in modes}


def _component_values(
    block: Any, code: str, positions: list[str]
) -> dict[str, Optional[float]]:
    row = block.get(code) if isinstance(block, dict) else None
    row = row if isinstance(row, dict) else {}
    return {pos: _as_float(row.get(pos)) for pos in positions}


def _active_metrics(db: Session, page_code: str) -> list[MetricDef]:
    stmt = (
        select(MetricDef)
        .where(MetricDef.page_code == page_code, MetricDef.is_active.is_(True))
        .order_by(MetricDef.sort_order, MetricDef.id)
    )
    return list(db.scalars(stmt).all())


def _load_competitors(db: Session, own: dict, project_modes: list[str], metrics: list[MetricDef]):
    out = []
    for ref in own.get("competitors") or []:
        if not isinstance(ref, dict):
            continue
        project_id = ref.get("project_id")
        sub_project_id = ref.get("sub_project_id")
        if not isinstance(project_id, int) or not isinstance(sub_project_id, int):
            continue
        sub = db.get(SubProject, sub_project_id)
        if sub is None or sub.project_id != project_id:
            continue  # 引用失效（竞品项目或子项目被删），静默跳过
        row = get_page_data(db, "sub_project", sub_project_id, "target_def")
        data = row.data if row else {}
        out.append(
            {
                "project_id": project_id,
                "project_name": sub.project.name,
                "sub_project_id": sub_project_id,
                "sub_project_name": sub.name,
                "modes": ordered_modes(data.get("modes")),
                "objective": {
                    m.code: _metric_values(data.get("objective"), m.code, project_modes)
                    for m in metrics
                },
            }
        )
    return out


def _normalize_damper(raw: Any) -> list[dict]:
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        position = item.get("position")
        out.append(
            {
                "position": position if position in ("front", "rear") else "front",
                "speed": _as_float(item.get("speed")),
                "force": _as_float(item.get("force")),
            }
        )
    return out


def build_target_view(db: Session, sub: SubProject, user: User) -> dict:
    project = sub.project

    own_row = get_page_data(db, "sub_project", sub.id, "target_def")
    own = own_row.data if own_row else {}
    project_modes = ordered_modes(own.get("modes"))

    platform = project.platform
    platform_data: dict = {}
    if platform is not None:
        prow = get_page_data(db, "platform", platform.id, "platform_target")
        platform_data = prow.data if prow else {}
    platform_modes = ordered_modes(platform_data.get("modes"))

    # 平台目标值按平台自己的模式展开；和项目模式取并集，保证两边的值都看得到。
    column_modes = list(dict.fromkeys([*project_modes, *platform_modes]))
    if not column_modes:
        column_modes = list(MODES)

    objective_metrics = _active_metrics(db, PAGE_OBJECTIVE)
    component_metrics = _active_metrics(db, PAGE_COMPONENT)
    competitors = _load_competitors(db, own, project_modes, objective_metrics)

    objective_rows = []
    for metric in objective_metrics:
        objective_rows.append(
            {
                "code": metric.code,
                "name": metric.name,
                "unit": metric.unit,
                "current": _metric_values(own.get("objective"), metric.code, project_modes),
                "platform": _metric_values(
                    platform_data.get("objective"), metric.code, column_modes
                ),
                "competitors": [
                    {
                        "project_id": c["project_id"],
                        "sub_project_id": c["sub_project_id"],
                        "project_name": c["project_name"],
                        "values": c["objective"].get(metric.code, {}),
                    }
                    for c in competitors
                ],
            }
        )

    component_rows = []
    for metric in component_metrics:
        component_rows.append(
            {
                "code": metric.code,
                "name": metric.name,
                "unit": metric.unit,
                "current": _component_values(
                    own.get("component"), metric.code, COMPONENT_POSITIONS
                ),
                "platform": _component_values(
                    platform_data.get("component"), metric.code, COMPONENT_POSITIONS
                ),
            }
        )

    return {
        "sub_project": {
            "id": sub.id,
            "name": sub.name,
            "front_suspension": sub.front_suspension,
            "rear_suspension": sub.rear_suspension,
            "n_node_date": sub.n_node_date.isoformat() if sub.n_node_date else None,
            "n_node_na": sub.n_node_na,
            "b_node_date": sub.b_node_date.isoformat() if sub.b_node_date else None,
            "b_node_na": sub.b_node_na,
            "has_target": sub.has_target,
        },
        "project": {
            "id": project.id,
            "name": project.name,
            "owner_id": project.owner_id,
            "owner_name": project.owner.display_name or project.owner.username,
            "curb_mass": project.curb_mass,
            "wheelbase": project.wheelbase,
            "platform_id": platform.id if platform else None,
            "platform_name": platform.name if platform else None,
            "can_edit": project.owner_id == user.id,
        },
        "cg_height": _as_float(own.get("cg_height")),
        "modes": project_modes,
        "editable_modes": project_modes,
        "column_modes": column_modes,
        "platform_target": {
            "platform_id": platform.id if platform else None,
            "platform_name": platform.name if platform else None,
            "modes": platform_modes,
            "cg_height": _as_float(platform_data.get("cg_height")),
        },
        "competitors": [
            {
                "project_id": c["project_id"],
                "project_name": c["project_name"],
                "sub_project_id": c["sub_project_id"],
                "sub_project_name": c["sub_project_name"],
                "modes": c["modes"],
            }
            for c in competitors
        ],
        "objective_rows": objective_rows,
        "component_rows": component_rows,
        "damper": _normalize_damper(own.get("damper")),
    }
