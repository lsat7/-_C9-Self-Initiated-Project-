# -*- coding: utf-8 -*-
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import claims as C  # noqa: E402


class TestSplitClaims(unittest.TestCase):
    def test_skips_headings_tables_and_code(self):
        md = "# 标题\n\n| a | b |\n|---|---|\n\n```\n- 代码里的假断言\n```\n\n- 真断言 1\n"
        items = C.split_claims(md)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].text, "真断言 1")

    def test_numbered_list(self):
        items = C.split_claims("1. 第一条断言\n2) 第二条断言\n")
        self.assertEqual([i.text for i in items], ["第一条断言", "第二条断言"])

    def test_label_only_line_skipped(self):
        items = C.split_claims("- 本周产出：\n- 有内容的断言\n")
        self.assertEqual(len(items), 1)

    def test_plain_sentence_requires_punctuation(self):
        items = C.split_claims("这一行没有句号所以不算\n这一行有句号，算一条断言。\n")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].line, 2)

    def test_paragraph_quote_skipped(self):
        items = C.split_claims("> 引用不是自己的断言。\n")
        self.assertEqual(items, [])


class TestAnchors(unittest.TestCase):
    def test_path_with_line_range(self):
        c = C.split_claims("- 改了 `src/calc.py:18-21` 的异常处理\n")[0]
        self.assertEqual(c.paths[0]["path"], "src/calc.py")
        self.assertEqual((c.paths[0]["start"], c.paths[0]["end"]), (18, 21))

    def test_path_with_hash_style_lines(self):
        c = C.split_claims("- 见 src/calc.py#L18-L21\n")[0]
        self.assertEqual(c.paths[0]["start"], 18)

    def test_numbers_with_units(self):
        c = C.split_claims("- 测试 7 个全部通过，提交 2 次\n")[0]
        units = [n["unit"] for n in c.numbers]
        self.assertIn("个", units)
        self.assertIn("次", units)

    def test_url_and_hash(self):
        c = C.split_claims("- 已推送 5dcef1f 到 https://github.com/lsa/demo\n")[0]
        self.assertEqual(c.hashes, ["5dcef1f"])
        self.assertTrue(c.urls and c.urls[0].startswith("https://github.com/lsa/demo"))

    def test_windows_path(self):
        c = C.split_claims("- 文件在 src\\calc.py 里\n")[0]
        self.assertEqual(c.paths[0]["path"], "src\\calc.py")

    def test_version_number_is_not_a_path(self):
        c = C.split_claims("- 发布 v1.0.0 版本\n")[0]
        self.assertEqual(c.paths, [])


class TestClassify(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(C.classify("修复了除零 bug"), "fix")
        self.assertEqual(C.classify("测试 7 个通过"), "test")
        self.assertEqual(C.classify("已推送仓库并公开"), "public")
        self.assertEqual(C.classify("随便写点什么"), "other")

    def test_vapor_marker(self):
        c = C.split_claims("- 整体显著提升\n")[0]
        self.assertTrue(c.vapor)
        c2 = C.split_claims("- 显著提升，覆盖率 92%\n")[0]
        self.assertFalse(c2.vapor)


class TestStats(unittest.TestCase):
    def test_stats_shape(self):
        items = C.split_claims("- 交付 a.py\n- 交付 b.py\n")
        st = C.stats(items)
        self.assertEqual(st["claims.count"], 2)
        self.assertEqual(st["claims.with_anchor"], 2)


if __name__ == "__main__":
    unittest.main()


class TestSoftWrap(unittest.TestCase):
    def test_continuation_line_merges(self):
        md = "- 第一行断言写了一半\n紧接着折行的后半句。\n- 第二条断言在这里\n"
        items = C.split_claims(md)
        self.assertEqual(len(items), 2)
        self.assertIn("后半句", items[0].text)

    def test_blank_line_breaks_merge(self):
        md = "- 第一条独立的断言内容\n\n这是一个独立的段落句子，应该单独算一条。\n"
        items = C.split_claims(md)
        self.assertEqual(len(items), 2)

    def test_emphasis_stripped(self):
        items = C.split_claims("- **加粗的断言** 内容\n")
        self.assertNotIn("**", items[0].text)


class TestDirAnchor(unittest.TestCase):
    def test_directory_token(self):
        c = C.split_claims("- 交付 `retrolens/` 目录\n")[0]
        self.assertTrue(c.paths[0].get("is_dir"))
        self.assertTrue(c.artifact_anchored)

    def test_numbers_only_is_not_artifact_anchored(self):
        c = C.split_claims("- 花了 6 小时，改了 3 个模块\n")[0]
        self.assertFalse(c.artifact_anchored)
        self.assertTrue(c.has_anchor)
