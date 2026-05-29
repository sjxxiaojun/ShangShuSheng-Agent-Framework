#!/usr/bin/env python3
"""
录事司 · 巡检与看板更新引擎
扫描各部信箱状态，更新看板，发现阻塞立即标记
"""

import json
import os
import re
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


def load_state() -> dict:
    state_path = f"{WORKSPACE_DIR}/state.json"
    with open(state_path, encoding="utf-8") as f:
        return json.load(f)


def read_inbox(dept: str, direction: str) -> str:
    """读取信箱内容，direction: 'to' 或 'from'"""
    path = f"{WORKSPACE_DIR}/inbox/{direction}-{dept}.md"
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def count_tickets(content: str) -> dict:
    """统计信箱中的任务单状态"""
    pending = len(re.findall(r"状态.*?`pending`", content))
    in_progress = len(re.findall(r"状态.*?`in-progress`", content))
    done = len(re.findall(r"状态.*?`done`", content))
    blocked = len(re.findall(r"状态.*?`blocked`", content))
    return {
        "pending": pending,
        "in_progress": in_progress,
        "done": done,
        "blocked": blocked,
    }


def inspect_all_departments() -> dict:
    """巡检所有部门状态"""
    results = {}
    for dept in DEPT_NAMES:
        to_content = read_inbox(dept, "to")
        from_content = read_inbox(dept, "from")
        to_stats = count_tickets(to_content)
        from_stats = count_tickets(from_content)

        # 判断是否有产出
        has_output = "（暂无）" not in from_content and len(from_content.strip()) > 100

        results[dept] = {
            "name": DEPT_NAMES[dept],
            "tasks_assigned": to_stats,
            "has_output": has_output,
            "blocked": to_stats["blocked"] > 0,
        }
    return results


def update_kanban(inspection: dict):
    """更新录事司看板"""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    kanban_path = f"{WORKSPACE_DIR}/kanban.md"

    blocked_lines = []
    active_lines = []
    done_lines = []

    for dept, info in inspection.items():
        name = info["name"]
        if info["blocked"]:
            blocked_lines.append(f"- ⚠️ {name} 有任务被阻塞，需录事司介入")
        elif info["has_output"]:
            done_lines.append(f"| {name} | 有产出 | {now} |")
        elif info["tasks_assigned"]["pending"] > 0 or info["tasks_assigned"]["in_progress"] > 0:
            total = info["tasks_assigned"]["pending"] + info["tasks_assigned"]["in_progress"]
            active_lines.append(f"| {name} | {total} 个任务单 | in-progress | P1 |")

    blocked_section = "\n".join(blocked_lines) if blocked_lines else "- 无"
    active_section = (
        "\n".join(active_lines)
        if active_lines
        else "| — | — | — | — |"
    )
    done_section = (
        "\n".join(done_lines)
        if done_lines
        else "| — | — | — |"
    )

    kanban_content = f"""# 录事司看板
更新时间：{now}

## 🔴 阻塞 / 需要关注
{blocked_section}

## 🟡 执行中
| 部门 | 任务 | 状态 | 优先级 |
|------|------|------|--------|
{active_section}

## 🟢 已完成（待验收）
| 部门 | 任务 | 完成时间 |
|------|------|----------|
{done_section}

## ✅ 已验收
（由尚书省验收后更新）

## 📝 RETROSPECTIVE（经验总结）
（每次任务完成后由录事司/尚书省填写）
"""

    with open(kanban_path, "w", encoding="utf-8") as f:
        f.write(kanban_content)


def print_status_report(inspection: dict):
    """打印状态简报（Conductor 风格）"""
    state = load_state()
    print("\n" + "=" * 50)
    print("📋 录事司 · 状态简报")
    print("=" * 50)
    print(f"任务：{state.get('mission', '（未启动）')[:50]}")
    print(f"阶段：{state.get('phase', 'idle')}")
    print(f"更新：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print()

    blockers = []
    for dept, info in inspection.items():
        name = info["name"]
        if info["blocked"]:
            status = "🔴 阻塞"
            blockers.append(name)
        elif info["has_output"]:
            status = "🟢 已完成"
        elif info["tasks_assigned"]["pending"] > 0:
            status = "🟡 执行中"
        else:
            status = "⚪ 待命"
        print(f"  {name}：{status}")

    if blockers:
        print(f"\n⚠️  阻塞项：{', '.join(blockers)} — 请立即介入")
        print("   下一步：查看对应信箱，解决阻塞后更新状态为 `pending`")
    else:
        all_done = all(info["has_output"] for info in inspection.values()
                       if info["tasks_assigned"]["pending"] > 0
                       or info["tasks_assigned"]["in_progress"] > 0
                       or info["has_output"])
        if all_done:
            print("\n✅ 所有部门均已完成，可以触发：尚书省，验收")
        else:
            print("\n⏳ 等待各部完成，可继续查看看板或等待通知")

    print("=" * 50 + "\n")


def inspect():
    """录事司主入口：执行全部巡检流程"""
    inspection = inspect_all_departments()
    update_kanban(inspection)
    print_status_report(inspection)
    return inspection


if __name__ == "__main__":
    inspect()
