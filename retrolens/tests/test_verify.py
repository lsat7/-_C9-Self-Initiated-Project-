# -*- coding: utf-8 -*-
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import claims as C, facts as F, inventory, render_md, verify as V  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_project")


class CheckCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv = inventory.scan(DEMO)
        cls.facts = F.from_inventory(cls.inv)

    def check(self, line):
        items = C.split_claims(line)
        self.assertEqual(len(items), 1, "应抽出恰好一条断言: %r" % line)
        V.run(items, self.inv, self.inv.root, self.facts)
        return items[0]


class TestPathEvidence(CheckCase):
    def test_existing_file_supported(self):
        c = self.check("- 交付了 `src/calc.py`")
        self.assertEqual(c.verdict, V.SUPPORTED)

    def test_missing_file_unsupported(self):
        c = self.check("- 交付了 `src/none.py`")
        self.assertEqual(c.verdict, V.UNSUPPORTED)
        self.assertIn("不存在", c.note)

    def test_line_span_ok(self):
        c = self.check("- 见 `src/calc.py:1-5`")
        self.assertEqual(c.verdict, V.SUPPORTED)

    def test_line_span_out_of_range(self):
        c = self.check("- 见 `src/calc.py:999-1001`")
        self.assertEqual(c.verdict, V.UNSUPPORTED)
        self.assertIn("越界", c.note)

    def test_basename_only_is_partial(self):
        c = self.check("- 改了 `test_calc.py`")
        self.assertEqual(c.verdict, V.PARTIAL)
        self.assertIn("仅文件名", c.evidence[0]["detail"])


class TestNumberEvidence(CheckCase):
    def test_file_count_match(self):
        c = self.check("- 交付物共 5 个文件")
        self.assertEqual(c.verdict, V.SUPPORTED)

    def test_file_count_conflict(self):
        c = self.check("- 交付物共 9 个文件")
        self.assertEqual(c.verdict, V.CONTRADICTED)
        self.assertIn("声称 9", c.note)

    def test_unknown_basis_is_not_a_conflict(self):
        c = self.check("- 覆盖率提升到 92%")
        self.assertEqual(c.verdict, V.UNVERIFIABLE)
        self.assertIn("覆盖率", c.note)

    def test_bare_percentage_is_not_a_coverage_claim(self):
        c = self.check("- 准确率从 88% 调到 94.8%")
        self.assertEqual(c.verdict, V.UNVERIFIABLE)
        self.assertIn("百分比", c.note)

    def test_loc_fact(self):
        total = int(self.facts["loc.total"])
        c = self.check("- 代码共 %d 行" % total)
        self.assertEqual(c.verdict, V.SUPPORTED)

    def test_ambiguous_line_count_is_not_a_conflict(self):
        c = self.check("- 代码 35 行，提交 2 次")
        self.assertNotEqual(c.verdict, V.CONTRADICTED)


class TestOtherVerdicts(CheckCase):
    def test_vapor(self):
        c = self.check("- 整体质量显著提升")
        self.assertEqual(c.verdict, V.VAPOR)

    def test_url_only_unverifiable(self):
        c = self.check("- 已开源到 https://github.com/lsa/demo")
        self.assertEqual(c.verdict, V.UNVERIFIABLE)

    def test_plain_statement_unverifiable(self):
        c = self.check("- 这一轮做得很累")
        self.assertEqual(c.verdict, V.UNVERIFIABLE)

    def test_path_plus_url_partial(self):
        c = self.check("- 交付 `src/calc.py` 并开源到 https://github.com/lsa/demo")
        self.assertEqual(c.verdict, V.PARTIAL)

    def test_plan_section_excluded(self):
        items = C.split_claims("## 下周计划\n\n- 接入 CI\n")
        self.assertEqual(items[0].verdict if items[0].verdict != "UNCHECKED" else "PLAN", "PLAN")


class TestCoverage(unittest.TestCase):
    def test_coverage_excludes_plan(self):
        md = "- 交付 `src/calc.py`\n- 显著提升\n\n## 下周计划\n\n- 再做点别的\n"
        items = C.split_claims(md)
        inv = inventory.scan(DEMO)
        V.run(items, inv, inv.root, F.from_inventory(inv))
        cov = render_md.coverage(items)
        self.assertEqual(cov["stated"], 2)
        self.assertEqual(cov["good"], 1)
        self.assertEqual(cov["percent"], 50.0)

    def test_tally_sums_to_total(self):
        md = "- 交付 `src/calc.py`\n- 共 9 个文件\n- 显著提升\n- 开源到 https://x.dev\n"
        items = C.split_claims(md)
        inv = inventory.scan(DEMO)
        V.run(items, inv, inv.root, F.from_inventory(inv))
        self.assertEqual(sum(V.tally(items).values()), len(items))


class TestRender(unittest.TestCase):
    def test_report_contains_sections(self):
        items = C.split_claims("- 交付 `src/calc.py`\n- 共 9 个文件\n- 显著提升\n")
        inv = inventory.scan(DEMO)
        V.run(items, inv, inv.root, F.from_inventory(inv))
        md = render_md.render(items, {"title": "demo", "root": DEMO, "files": 5,
                                      "loc": 103, "aar": "x.md", "generated_at": "now"})
        self.assertIn("## 二、逐条判定", md)
        self.assertIn("矛盾", md)
        self.assertIn("证据命中率", md)


if __name__ == "__main__":
    unittest.main()
