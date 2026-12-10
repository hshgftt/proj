"""静态字典：模式选项与默认指标。

指标放在数据库里（MetricDef），这里只是初始化时的默认值。
"""

from __future__ import annotations

# 模式：固定三种，可多选。前端从 /api/meta 取，不在前端硬编码。
MODES: list[str] = ["标准", "运动", "舒适"]

PAGE_OBJECTIVE = "objective"
PAGE_COMPONENT = "component"

# (page_code, code, name, unit, sort_order)
DEFAULT_METRICS: list[tuple[str, str, str, str, int]] = [
    (PAGE_OBJECTIVE, "response_time", "响应时间", "s", 10),
    (PAGE_OBJECTIVE, "understeer_gradient", "不足转向度", "°/g", 20),
    (PAGE_OBJECTIVE, "vdv", "振动剂量值", "m/s^1.75", 30),
    (PAGE_COMPONENT, "spring", "弹簧", "N/mm", 10),
    (PAGE_COMPONENT, "stabilizer_bar", "稳定杆", "N/mm", 20),
]

# 零部件表格固定分前悬 / 后悬两列
COMPONENT_POSITIONS: list[str] = ["front", "rear"]
