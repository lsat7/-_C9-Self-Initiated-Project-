# -*- coding: utf-8 -*-
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import claims as C  # noqa: E402

TABLE_MD = """# 改进表

| 项 | 证据 | 优先级 |
|---|---|---|
| 降级链文档化 | 在 `classify.py` 头部写明优先级 | 高 |
| 接真实 API | `llm_solver.py` 已就绪，测试 49 个通过 | 高 |
"""


class TestTableClaims(unittest.TestCase):
    def test_header_and_separator_skipped(self):
        items = C.split_claims(TABLE_MD)
        self.assertEqual(len(items), 2)
        self.assertTrue(all(c.is_table for c in items))
        self.assertFalse(items[0].text.startswith("项；证据"))

    def test_cells_joined_with_semicolon(self):
        items = C.split_claims(TABLE_MD)
        self.assertEqual(items[0].text, "降级链文档化；在 `classify.py` 头部写明优先级；高")

    def test_anchors_from_cells(self):
        items = C.split_claims(TABLE_MD)
        self.assertEqual(items[0].paths[0]["path"], "classify.py")
        self.assertTrue(items[1].numbers)

    def test_escaped_pipe_is_literal(self):
        md = "| 名称 | 说明 |\n|---|---|\n| 左边 | 含竖线 b \\| c 的说明 |\n"
        items = C.split_claims(md)
        self.assertIn("b | c", items[0].text)

    def test_empty_cells_collapsed(self):
        md = "| 甲 | 乙 | 丙 |\n|---|---|---|\n| 第一格 |  | 第三格 |\n"
        items = C.split_claims(md)
        self.assertEqual(items[0].text, "第一格；第三格")

    def test_table_in_fence_ignored(self):
        md = "```\n| a | b |\n|---|---|\n| x | y |\n```\n"
        self.assertEqual(C.split_claims(md), [])

    def test_ids_continue_across_bullets_and_tables(self):
        md = "- 第一条断言内容\n\n| 名称 | 说明 |\n|---|---|\n| 表格里的第一行 | 也要算一条断言 |\n\n- 第二条断言内容\n"
        items = C.split_claims(md)
        self.assertEqual([c.id for c in items], ["C01", "C02", "C03"])

    def test_plan_section_inherited(self):
        md = "## 下周计划\n\n| 事项 | 说明 |\n|---|---|\n| 接 CI | 挂 push 钩子 |\n"
        items = C.split_claims(md)
        self.assertTrue(items[0].is_plan)

    def test_line_numbers_point_at_table_row(self):
        items = C.split_claims(TABLE_MD)
        self.assertEqual(items[0].line, 5)


if __name__ == "__main__":
    unittest.main()
