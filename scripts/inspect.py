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


SECTION_HEADING = re.compile(r"^ {0,3}(#{1,2})[ \t]+(.+?)\s*$")
CODE_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HUMAN_HEADINGS = {"✅ 已验收", "📝 RETROSPECTIVE（经验总结）"}


def refresh_generated_sections(board: str, now: str, generated: dict) -> str:
    """Refresh known generated sections; leave other text and line endings alone."""
    lines = board.splitlines(keepends=True)
    boundaries = []
    fence = None
    human_start = len(lines)
    for index, line in enumerate(lines):
        raw = line.rstrip("\r\n")
        match = CODE_FENCE.match(raw)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2].strip():
                fence = None
            continue
        if match:
            fence = match[1]
            continue

        match = SECTION_HEADING.match(raw)
        if not match:
            continue
        title = re.sub(r"[ \t]+#+$", "", match[2])
        if match[1] == "##" and title in HUMAN_HEADINGS:
            # The template places human notes last; preserve everything from here.
            human_start = index
            break
        boundaries.append((index, title if match[1] == "##" else None))

    updates = []
    for (start, title), (end, _) in zip(boundaries, boundaries[1:] + [(human_start, None)]):
        if title not in generated:
            continue
        newline = "\r\n" if lines[start].endswith("\r\n") else "\n"
        if not lines[start].endswith("\n"):
            lines[start] += newline
        updates.append((start + 1, end, generated[title].replace("\n", newline) + newline * 2))
    if updates:
        # Update only the generated timestamp in the standard board header.
        if len(lines) > 1 and lines[0].rstrip("\r\n") == "# 录事司看板" and lines[1].startswith("更新时间："):
            ending = lines[1][len(lines[1].rstrip("\r\n")):]
            lines[1] = f"更新时间：{now}{ending}"
        for start, end, replacement in reversed(updates):
            lines[start:end] = [replacement]
    return "".join(lines)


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

    generated = {
        "🔴 阻塞 / 需要关注": blocked_section,
        "🟡 执行中": "| 部门 | 任务 | 状态 | 优先级 |\n|------|------|------|--------|\n" + active_section,
        "🟢 已完成（待验收）": "| 部门 | 任务 | 完成时间 |\n|------|------|----------|\n" + done_section,
    }
    try:
        with open(kanban_path, encoding="utf-8", newline="") as f:
            existing = f.read()
    except FileNotFoundError:
        existing = None

    if existing is None:
        kanban_content = f"# 录事司看板\n更新时间：{now}\n\n"
        kanban_content += "".join(f"## {title}\n{body}\n\n" for title, body in generated.items())
        kanban_content += (
            "## ✅ 已验收\n（由尚书省验收后更新）\n\n"
            "## 📝 RETROSPECTIVE（经验总结）\n（每次任务完成后由录事司/尚书省填写）\n"
        )
    else:
        kanban_content = refresh_generated_sections(existing, now, generated)
        if kanban_content == existing:
            return

    with open(kanban_path, "w", encoding="utf-8", newline="") as f:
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
