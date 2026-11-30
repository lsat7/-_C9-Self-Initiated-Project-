# -*- coding: utf-8 -*-
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import claims as C, facts as F, inventory, metrics, render_html, verify as V  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_project")
AAR = os.path.join(ROOT, "examples", "demo_AAR.md")


def load():
    inv = inventory.scan(DEMO)
    fm = F.merge(F.from_inventory(inv), F.from_test_log(
        open(os.path.join(DEMO, "artifacts", "test.log"), encoding="utf-8").read()))
    items = C.split_claims(open(AAR, encoding="utf-8").read())
    V.run(items, inv, inv.root, fm)
    return inv, items


class TestMetrics(unittest.TestCase):
    def test_grade_boundaries(self):
        self.assertEqual(metrics.grade(95, 0, 10), "A")
        self.assertEqual(metrics.grade(95, 2, 10), "B")
        self.assertEqual(metrics.grade(80, 1, 10), "B")
        self.assertEqual(metrics.grade(55, 2, 10), "C")
        self.assertEqual(metrics.grade(20, 9, 10), "D")

    def test_grade_needs_a_minimum_sample(self):
        self.assertEqual(metrics.grade(95, 0, 2), "N/A")

    def test_one_contradiction_blocks_a_grade(self):
        self.assertEqual(metrics.grade(99, 1, 10), "B")

    def test_counts_consistent(self):
        _, items = load()
        m = metrics.compute(items)
        self.assertEqual(sum(m["counts"].values()), m["claims"])
        self.assertEqual(m["stated"] + m["plan"], m["claims"])
        self.assertGreater(m["anchor_rate"], 0)

    def test_rate_matches_manual(self):
        _, items = load()
        m = metrics.compute(items)
        good = [c for c in items if not c.is_plan and c.has_anchor
                and c.verdict in (V.SUPPORTED, V.PARTIAL)]
        self.assertAlmostEqual(m["evidence_rate"], round(100.0 * len(good) / m["anchored"], 1))
        self.assertLessEqual(m["evidence_rate"], 100.0)

    def test_empty_claims(self):
        m = metrics.compute([])
        self.assertEqual(m["coverage_percent"], 0.0)
        self.assertEqual(m["grade"], "N/A")


class TestHtmlReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv, cls.items = load()
        cls.html = render_html.render(cls.items, {
            "title": "demo", "root": DEMO, "files": 5, "loc": 107,
            "aar": "demo_AAR.md", "generated_at": "2026-11-29T00:00:00Z"})

    def test_self_contained(self):
        self.assertNotIn("<script", self.html.lower())
        self.assertNotRegex(self.html, r'(src|href)="https?://')

    def test_has_doctype_and_lang(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>"))
        self.assertIn('lang="zh-CN"', self.html)

    def test_rows_match_claims(self):
        self.assertEqual(self.html.count("<tr><td class='id'>"), len(self.items))

    def test_escapes_html(self):
        evil = C.split_claims("- 交付 `<script>alert(1)</script>` 文件")
        V.run(evil, self.inv, self.inv.root, F.from_inventory(self.inv))
        out = render_html.render(evil, {"title": "<b>x</b>", "root": ".", "files": 1,
                                        "loc": 1, "aar": "a.md", "generated_at": "t"})
        self.assertNotIn("<script>alert", out)
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("<b>x</b>", out)

    def test_no_unfilled_placeholders(self):
        self.assertIsNone(re.search(r"\{[a-z_]+\}", self.html))


if __name__ == "__main__":
    unittest.main()
