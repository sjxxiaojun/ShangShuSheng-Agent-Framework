#!/usr/bin/env python3
"""
尚书省 · 快速启动脚本
初始化工作空间目录结构与 state.json
"""

import json
import os
from datetime import datetime, timezone

WORKSPACE_DIR = ".shangshu"

DIRS = [
    f"{WORKSPACE_DIR}/inbox",
    f"{WORKSPACE_DIR}/archive",
]

DEPARTMENTS = ["lisi", "hubi", "libu", "bingbu", "xingbu", "gongbu"]
DEPT_NAMES = {
    "lisi": "吏部",
    "hubi": "户部",
    "libu": "礼部",
    "bingbu": "兵部",
    "xingbu": "刑部",
    "gongbu": "工部",
}

INBOX_TEMPLATE = """# {name} · 信箱
> 由录事司统一管理，任何任务单由录事司下发，完成后结果回写此文件。

## 📥 待处理任务单

（暂无）

## 📤 已完成产出

（暂无）
"""

KANBAN_TEMPLATE = """# 录事司看板
更新时间：{now}

## 🔴 阻塞 / 需要关注
- 无

## 🟡 执行中
| 部门 | 任务 | 状态 | 优先级 |
|------|------|------|--------|
|      |      |      |        |

## 🟢 已完成（待验收）
| 部门 | 任务 | 完成时间 |
|------|------|----------|
|      |      |          |

## ✅ 已验收
（无）

## 📝 RETROSPECTIVE（经验总结）
（每次任务完成后由录事司/尚书省填写）
"""

STATE_TEMPLATE = {
    "active": False,
    "mission": "",
    "phase": "idle",
    "departments_involved": [],
    "started_at": None,
    "updated_at": None,
    "blockers": [],
    "learned": [],
}


def init_workspace():
    """初始化尚书省工作空间"""
    print("🏛️ 尚书省工作空间初始化中...\n")

    # 创建目录
    for d in DIRS:
        os.makedirs(d, exist_ok=True)
        print(f"  ✓ 目录创建：{d}")

    # 创建各部信箱
    for dept in DEPARTMENTS:
        name = DEPT_NAMES[dept]
        # 待处理
        to_path = f"{WORKSPACE_DIR}/inbox/to-{dept}.md"
        if not os.path.exists(to_path):
            with open(to_path, "w", encoding="utf-8") as f:
                f.write(INBOX_TEMPLATE.format(name=f"{name} · 待处理"))
            print(f"  ✓ 信箱创建：{to_path}")

        # 已完成回报
        from_path = f"{WORKSPACE_DIR}/inbox/from-{dept}.md"
        if not os.path.exists(from_path):
            with open(from_path, "w", encoding="utf-8") as f:
                f.write(INBOX_TEMPLATE.format(name=f"{name} · 产出回报"))
            print(f"  ✓ 信箱创建：{from_path}")

    # 创建看板
    kanban_path = f"{WORKSPACE_DIR}/kanban.md"
    if not os.path.exists(kanban_path):
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        with open(kanban_path, "w", encoding="utf-8") as f:
            f.write(KANBAN_TEMPLATE.format(now=now))
        print(f"  ✓ 看板创建：{kanban_path}")

    # 创建 state.json
    state_path = f"{WORKSPACE_DIR}/state.json"
    if not os.path.exists(state_path):
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(STATE_TEMPLATE, f, ensure_ascii=False, indent=2)
        print(f"  ✓ 状态文件：{state_path}")

    # 创建汇总报告占位
    summary_path = f"{WORKSPACE_DIR}/summary.md"
    if not os.path.exists(summary_path):
        with open(summary_path, "w", encoding="utf-8") as f:
            f.write("# 录事司汇总报告\n\n（等待各部完成任务后由录事司填写）\n")
        print(f"  ✓ 汇总报告：{summary_path}")

    print("\n🎉 尚书省工作空间初始化完成！")
    print(f"   工作目录：{os.path.abspath(WORKSPACE_DIR)}/")
    print("\n使用方式：")
    print("  尚书省，启动 — 告知您的任务，Agent将作为尚书省接令并启动六部协作")
    print("  录事司，状态 — 查看当前看板进度")
    print("  尚书省，验收 — 触发最终验收流程")


if __name__ == "__main__":
    init_workspace()
