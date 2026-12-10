"""接口冒烟测试。

用标准库 urllib，避免 shell 传中文参数时的编码问题。
用法：python scripts/smoke_test.py [base_url]
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
TOKEN = ""
FAILED: list[str] = []


def _request(method: str, path: str, body: dict | None, auth: bool) -> tuple[int, object]:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json; charset=utf-8")
    if auth and TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    try:
        with urllib.request.urlopen(req) as resp:
            raw, status = resp.read().decode("utf-8"), resp.status
    except urllib.error.HTTPError as exc:
        raw, status = exc.read().decode("utf-8"), exc.code
    try:
        return status, (json.loads(raw) if raw else None)
    except json.JSONDecodeError:
        return status, raw


def call(method: str, path: str, body: dict | None = None, expect: int = 200, auth: bool = True):
    status, payload = _request(method, path, body, auth)
    if status != expect:
        FAILED.append(f"{method} {path} -> {status}（期望 {expect}）{str(payload)[:200]}")
        print(f"  FAIL {method} {path} -> {status}（期望 {expect}）{str(payload)[:160]}")
        return None
    return payload


def expect_status(method: str, path: str, body: dict | None, status: int, label: str) -> None:
    actual, payload = _request(method, path, body, True)
    if actual == status:
        print(f"  ok   {label}")
    else:
        FAILED.append(f"{label}: 实际 {actual}（期望 {status}）{str(payload)[:200]}")
        print(f"  FAIL {label}: 实际 {actual}（期望 {status}）{str(payload)[:160]}")


def check(label: str, condition: bool, extra: str = "") -> None:
    if condition:
        print(f"  ok   {label}")
    else:
        FAILED.append(f"{label} {extra}")
        print(f"  FAIL {label} {extra}")


def main() -> int:
    global TOKEN

    print("[1] 健康检查与登录")
    check("health", call("GET", "/api/health")["status"] == "ok")
    login = call("POST", "/api/auth/login", {"username": "zhangsan", "password": "123456"})
    check("登录成功", bool(login and login.get("access_token")))
    TOKEN = login["access_token"]
    expect_status("POST", "/api/auth/login", {"username": "zhangsan", "password": "bad"}, 401, "错误密码 401")
    TOKEN = ""
    expect_status("GET", "/api/projects", None, 401, "未登录访问项目列表 401")
    TOKEN = login["access_token"]

    print("[2] 项目列表：全部可见，权限按创建者判定")
    projects = call("GET", "/api/projects")
    check("能看到全部种子项目", len(projects) >= 3, str(len(projects)))
    mine = [p for p in projects if p["can_edit"]]
    others = [p for p in projects if not p["can_edit"]]
    check("有可编辑项目", len(mine) >= 1)
    check("有他人项目（只读）", len(others) >= 1)

    print("[3] 只读校验：他人项目写入必须 403")
    other = others[0]
    expect_status("PATCH", f"/api/projects/{other['id']}", {"curb_mass": 1999}, 403, "改他人项目 403")
    other_subs = call("GET", f"/api/projects/{other['id']}/sub-projects")
    check("他人子项目可读", len(other_subs) >= 1)
    expect_status("PATCH", f"/api/sub-projects/{other_subs[0]['id']}", {"name": "hack"}, 403, "改他人子项目 403")
    expect_status("PUT", f"/api/sub-projects/{other_subs[0]['id']}/target", {"modes": ["标准"]}, 403, "存他人目标定义 403")

    print("[4] 新建项目 + 开发策划字段")
    created = call(
        "POST",
        "/api/projects",
        {"name": "冒烟-B项目", "description": "脚本创建", "platform_id": 1, "curb_mass": 1700.0, "wheelbase": 2700.0},
        expect=201,
    )
    check("创建成功", bool(created and created["id"]))
    check("创建者为当前用户", created["can_edit"] is True)
    pid = created["id"]
    patched = call("PATCH", f"/api/projects/{pid}", {"curb_mass": 1725.0, "platform_id": 2})
    check("修改质量与平台", patched["curb_mass"] == 1725.0 and patched["platform_id"] == 2)

    print("[5] 子项目：N/B 节点与 has_target")
    only_n = call(
        "POST",
        f"/api/projects/{pid}/sub-projects",
        {"name": "B-只填N", "front_suspension": "麦弗逊", "rear_suspension": "扭力梁", "n_node_date": "2026-06-01", "b_node_na": True},
        expect=201,
    )
    check("只填 N → has_target", only_n["has_target"] is True)
    none_at_all = call(
        "POST",
        f"/api/projects/{pid}/sub-projects",
        {"name": "B-都没填", "n_node_na": True, "b_node_na": True},
        expect=201,
    )
    check("都填「无」→ 无目标定义", none_at_all["has_target"] is False)
    fixed = call("PATCH", f"/api/sub-projects/{none_at_all['id']}", {"b_node_date": "2026-12-01"})
    check("补上 B 日期后出现目标定义", fixed["has_target"] is True and fixed["b_node_na"] is False)

    print("[6] 目标定义：保存与聚合视图")
    sid = only_n["id"]
    saved = call(
        "PUT",
        f"/api/sub-projects/{sid}/target",
        {
            "cg_height": 0.5,
            "modes": ["标准", "舒适"],
            "competitors": [{"project_id": other["id"], "sub_project_id": other_subs[0]["id"]}],
            "objective": {"response_time": {"标准": 0.3, "舒适": 0.4}},
            "component": {"spring": {"front": 27, "rear": 31}},
            "damper": [{"position": "front", "speed": 0.1, "force": 500}],
        },
    )
    check("保存成功", bool(saved))
    view = call("GET", f"/api/sub-projects/{sid}/target-view")
    check("引用开发策划的质量/轴距", view["project"]["curb_mass"] == 1725.0 and view["project"]["wheelbase"] == 2700.0)
    check("模式按保存值", view["modes"] == ["标准", "舒适"], str(view["modes"]))
    check("列模式取并集（平台 P2 是 标准/运动）", view["column_modes"] == ["标准", "舒适", "运动"], str(view["column_modes"]))
    rt = next(r for r in view["objective_rows"] if r["code"] == "response_time")
    check("当前项目值", rt["current"] == {"标准": 0.3, "舒适": 0.4})
    check("平台目标值按平台模式展开", set(rt["platform"].keys()) == {"标准", "运动", "舒适"})
    check("竞品值已带入", len(rt["competitors"]) == 1 and rt["competitors"][0]["values"]["标准"] is not None)
    check("减震器行保留", len(view["damper"]) == 1 and view["damper"][0]["force"] == 500.0)
    comp = view["component_rows"][0]
    check("零部件前/后悬", comp["current"] == {"front": 27.0, "rear": 31.0})
    check("零部件平台值只读带入", comp["platform"]["front"] is not None)

    print("[7] 目标定义的非法输入")
    expect_status("PUT", f"/api/sub-projects/{sid}/target", {"modes": ["标准"], "competitors": [{"project_id": pid, "sub_project_id": sid}]}, 400, "选自己为竞品车 400")
    expect_status("PUT", f"/api/sub-projects/{sid}/target", {"modes": ["标准"], "competitors": [{"project_id": pid, "sub_project_id": other_subs[0]["id"]}]}, 400, "竞品引用不匹配 400")

    print("[8] 平台：增删改名 + 平台目标")
    plat = call("POST", "/api/platforms", {"name": "冒烟P9", "description": "临时"}, expect=201)
    check("新建平台", bool(plat and plat["id"]))
    expect_status("POST", "/api/platforms", {"name": "冒烟P9"}, 400, "重名 400")
    renamed = call("PATCH", f"/api/platforms/{plat['id']}", {"name": "冒烟P9-改"})
    check("改名", renamed["name"] == "冒烟P9-改")
    call("PUT", f"/api/platforms/{plat['id']}/target", {"cg_height": 0.61, "modes": ["标准"], "objective": {"vdv": {"标准": 0.7}}, "component": {"spring": {"front": 1, "rear": 2}}})
    pt = call("GET", f"/api/platforms/{plat['id']}/target")
    check("平台目标已保存", pt["cg_height"] == 0.61 and pt["objective"]["vdv"]["标准"] == 0.7)
    deleted = call("DELETE", f"/api/platforms/{plat['id']}")
    check("删除平台", deleted["deleted"] == plat["id"])

    print("[9] 删除项目（级联子项目）")
    check("删除项目", call("DELETE", f"/api/projects/{pid}")["deleted"] == pid)
    expect_status("GET", f"/api/projects/{pid}", None, 404, "删除后 404")

    print("[10] 字典")
    meta = call("GET", "/api/meta")
    check("模式三种", meta["modes"] == ["标准", "运动", "舒适"])
    check("客观指标三项", len(meta["objective_metrics"]) == 3)
    check("零部件两项", len(meta["component_metrics"]) == 2)

    print()
    if FAILED:
        print(f"失败 {len(FAILED)} 项：")
        for item in FAILED:
            print("  -", item)
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
