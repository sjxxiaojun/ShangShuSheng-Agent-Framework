#!/usr/bin/env python3
"""
录事司 · 任务拆解与分发引擎
将尚书省接收的指令拆解为各部任务单，写入对应信箱
"""

import json
import os
from datetime import datetime, timezone


WORKSPACE_DIR = ".shangshu"
DEPT_NAMES = {
    "lisi":   "吏部",
    "hubi":   "户部",
    "libu":   "礼部",
    "bingbu": "兵部",
    "xingbu": "刑部",
    "gongbu": "工部",
}

DEPT_DOMAINS = {
    "hubi":   ["金融", "股票", "A股", "分析", "资金", "资产", "财务", "量化", "回测"],
    "gongbu": ["代码", "开发", "实现", "编程", "脚本", "函数", "系统", "工程", "部署"],
    "libu":   ["学术", "文献", "综述", "文档", "报告", "写作", "论文", "整理", "知识"],
    "bingbu": ["策略", "竞争", "情报", "市场", "风险", "推演", "预测", "对比"],
    "xingbu": ["审计", "合规", "安全", "测试", "验收", "检查", "Review", "审查"],
    "lisi":   ["调度", "协调", "管理", "分配", "跟踪"],
}


def load_state():
    state_path = f"{WORKSPACE_DIR}/state.json"
    if not os.path.exists(state_path):
        raise FileNotFoundError("工作空间未初始化，请先运行 init_workspace.py")
    with open(state_path, encoding="utf-8") as f:
        return json.load(f)


def save_state(state: dict):
    state_path = f"{WORKSPACE_DIR}/state.json"
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def detect_departments(mission: str) -> list[str]:
    """根据任务描述自动推断相关部门"""
    involved = []
    mission_lower = mission.lower()
    for dept, keywords in DEPT_DOMAINS.items():
        if any(kw in mission_lower for kw in keywords):
            if dept not in involved:
                involved.append(dept)
    # 如果有工部任务，默认加入刑部做审计
    if "gongbu" in involved and "xingbu" not in involved:
        involved.append("xingbu")
    # 至少要有一个部门
    if not involved:
        involved = ["lisi"]  # 默认吏部接收并分析
    return involved


def write_task_ticket(
    dept: str,
    task_id: str,
    description: str,
    input_data: str,
    expected_output: str,
    priority: str = "P1",
    depends_on: list = None,
):
    """向指定部门信箱写入任务单"""
    inbox_path = f"{WORKSPACE_DIR}/inbox/to-{dept}.md"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    dept_name = DEPT_NAMES.get(dept, dept)

    ticket = f"""
---

## 任务单 #{task_id}
- **下发时间**: {now}
- **下发部门**: {dept_name}
- **优先级**: {priority}
- **状态**: `pending`
- **依赖**: {", ".join(depends_on) if depends_on else "无"}

### 任务描述
{description}

### 输入数据
{input_data}

### 预期产出
{expected_output}

### 验收标准（Pass/Fail）
- [ ] 产出完整，无遗漏
- [ ] 结论明确，有数据支撑
- [ ] 格式规范（Markdown）
"""

    # 读取现有内容并插入新任务
    with open(inbox_path, "a", encoding="utf-8") as f:
        f.write(ticket)
    print(f"  📨 任务单 #{task_id} → {dept_name}")


def dispatch(mission: str, manual_depts: list = None):
    """
    录事司主入口：接收任务描述，分析并分发给各部

    Args:
        mission: 尚书省下达的任务描述
        manual_depts: 手动指定部门列表（可选，不指定则自动推断）
    """
    print(f"\n📋 录事司 · 接收任务：{mission[:60]}...\n")

    state = load_state()
    now = datetime.now(timezone.utc).isoformat()
    state["active"] = True
    state["mission"] = mission
    state["phase"] = "decompose"
    state["started_at"] = now

    # 推断涉及部门
    departments = manual_depts or detect_departments(mission)
    state["departments_involved"] = departments
    save_state(state)

    dept_names = [DEPT_NAMES.get(d, d) for d in departments]
    print(f"  🔍 推断涉及部门：{', '.join(dept_names)}")
    print(f"  ⚡ 并行分析依赖关系...\n")

    # 注意：实际任务拆解应由 LLM 完成
    # 这里提供占位逻辑，实际调用时由 Agent 填入具体任务描述
    task_counter = 1
    for dept in departments:
        write_task_ticket(
            dept=dept,
            task_id=f"{datetime.now().strftime('%m%d')}-{task_counter:03d}",
            description=f"[由录事司自动分配] 请根据以下任务描述，执行{DEPT_NAMES.get(dept, dept)}职责范围内的工作：\n\n{mission}",
            input_data="详见尚书省下达的原始指令",
            expected_output=f"{DEPT_NAMES.get(dept, dept)}标准产出格式",
            priority="P1",
        )
        task_counter += 1

    state["phase"] = "executing"
    save_state(state)

    print(f"\n✅ 录事司分发完成，共 {len(departments)} 个部门收到任务单")
    print(f"   运行 `python scripts/inspect.py` 查看各部执行状态")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("用法: python dispatch.py '任务描述'")
        sys.exit(1)
    dispatch(" ".join(sys.argv[1:]))
