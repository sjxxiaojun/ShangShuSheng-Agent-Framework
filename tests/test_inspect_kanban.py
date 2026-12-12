from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class InspectKanbanTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run_script("init_workspace.py")
        self.workspace = self.root / ".shangshu"
        self.board = self.workspace / "kanban.md"

    def run_script(self, script):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / script)],
            cwd=self.root,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def inbox(self, filename, body):
        (self.workspace / "inbox" / filename).write_text(body, encoding="utf-8")

    def test_refresh_preserves_human_notes_byte_for_byte(self):
        original = self.board.read_text(encoding="utf-8")
        prefix = original.split("## ✅ 已验收\n", 1)[0]
        prefix = prefix.replace("更新时间：", "更新时间：过期-")
        prefix += "## 项目备注\n\n自定义记录  \n\n"
        human = (
            "## ✅ 已验收\n\n- 已验收交付物 A  \n\n"
            "### 验收备注\n\n保留本行\n\n"
            "```md\n## 🟡 执行中\n这是文档示例\n```\n\n"
            "## 📝 RETROSPECTIVE（经验总结）\n\n"
            "### 后续建议\n\n先模拟再上线  "
        ).replace("\n", "\r\n").encode("utf-8")
        self.board.write_bytes(prefix.replace("\n", "\r\n").encode("utf-8") + human)

        self.inbox("to-lisi.md", "状态：`blocked`\n")
        self.inbox("to-hubi.md", "状态：`pending`\n")
        self.inbox("from-gongbu.md", "交付说明。" * 30)
        self.run_script("inspect.py")

        first = self.board.read_bytes()
        self.assertTrue(first.endswith(human))
        board = first.decode("utf-8")
        self.assertIn("## 项目备注\r\n\r\n自定义记录  \r\n\r\n", board)
        self.assertIn("⚠️ 吏部 有任务被阻塞", board)
        self.assertIn("| 户部 | 1 个任务单 | in-progress | P1 |", board)
        self.assertIn("| 工部 | 有产出 |", board)
        self.assertNotIn("更新时间：过期-", board)

        self.inbox("to-lisi.md", "状态：`pending`\n")
        self.run_script("inspect.py")
        second = self.board.read_bytes()
        self.assertTrue(second.endswith(human))
        self.assertNotIn("⚠️ 吏部 有任务被阻塞", second.decode("utf-8"))
        self.assertIn("| 吏部 | 1 个任务单 | in-progress | P1 |", second.decode("utf-8"))

    def test_unrecognized_existing_board_is_not_overwritten(self):
        custom = (
            "# 自定义看板\n\n"
            "~~~markdown\n## 🟡 执行中\n不是真正的看板标题\n~~~\n"
            "一条私人备注  "
        ).encode("utf-8")
        self.board.write_bytes(custom)
        self.run_script("inspect.py")
        self.assertEqual(self.board.read_bytes(), custom)

    def test_missing_board_is_created_with_default_sections(self):
        self.board.unlink()
        self.inbox("to-lisi.md", "状态：`blocked`\n")
        self.run_script("inspect.py")
        report = self.board.read_text(encoding="utf-8")
        self.assertIn("## ✅ 已验收", report)
        self.assertIn("## 📝 RETROSPECTIVE（经验总结）", report)
        self.assertIn("⚠️ 吏部 有任务被阻塞", report)

    def test_last_generated_heading_without_final_newline(self):
        self.board.write_text("# 录事司看板\n\n## 🟡 执行中", encoding="utf-8")
        self.run_script("inspect.py")
        self.assertIn("## 🟡 执行中\n| 部门", self.board.read_text(encoding="utf-8"))
