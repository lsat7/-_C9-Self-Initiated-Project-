# -*- coding: utf-8 -*-
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import diff, profile  # noqa: E402


def report(metrics, claims):
    return {"metrics": metrics, "claims": claims}


class TestDiff(unittest.TestCase):
    def setUp(self):
        self.old = report(
            {"evidence_rate": 50.0, "anchor_rate": 40.0, "coverage_percent": 30.0,
             "contradictions": 2, "cross_conflicts": 1, "duplicates": 0,
             "stated": 10, "evidence_density": 1.2},
            [{"text": "交付物共 9 个文件", "verdict": "CONTRADICTED"},
             {"text": "测试 12 个全部通过", "verdict": "SUPPORTED"}])
        self.new = report(
            {"evidence_rate": 88.0, "anchor_rate": 60.0, "coverage_percent": 70.0,
             "contradictions": 0, "cross_conflicts": 0, "duplicates": 0,
             "stated": 11, "evidence_density": 1.6},
            [{"text": "交付物共 5 个文件", "verdict": "SUPPORTED"},
             {"text": "测试 12 个全部通过", "verdict": "SUPPORTED"},
             {"text": "新增一条关于 CI 的断言", "verdict": "UNVERIFIABLE"}])

    def test_metric_deltas(self):
        r = diff.compare(self.old, self.new)
        by_key = {m["key"]: m for m in r["metrics"]}
        self.assertEqual(by_key["evidence_rate"]["delta"], 38.0)
        self.assertEqual(by_key["contradictions"]["delta"], -2)

    def test_rewrite_detected_as_change(self):
        r = diff.compare(self.old, self.new)
        self.assertEqual(len(r["changed"]), 1)
        self.assertEqual(r["changed"][0]["before"], "CONTRADICTED")
        self.assertEqual(r["changed"][0]["after"], "SUPPORTED")

    def test_added_and_dropped(self):
        r = diff.compare(self.old, self.new)
        self.assertEqual(len(r["added"]), 1)
        self.assertEqual(r["dropped"], [])

    def test_render_has_table(self):
        text = diff.render(diff.compare(self.old, self.new), "old.json", "new.json")
        self.assertIn("证据命中率", text)
        self.assertIn("判定变化", text)

    def test_identical_reports(self):
        r = diff.compare(self.new, self.new)
        self.assertEqual(r["changed"], [])
        self.assertIn("未变化", diff.render(r, "a", "b"))


class TestProfile(unittest.TestCase):
    AAR = """# Week 3

## 做了什么

- 交付了 `src/calc.py`

## 哪些有效

- 先写测试

## 哪些无效

- print 调试

## 动力检查

- 本周动力 7 分

## 下周计划

- 接 CI
"""

    def test_complete(self):
        r = profile.check(self.AAR, "c9")
        self.assertTrue(r["complete"])
        self.assertEqual(r["motivation_score"], 7)

    def test_missing_section(self):
        r = profile.check("# x\n\n## 做了什么\n\n- 交付\n", "c9")
        self.assertFalse(r["complete"])
        self.assertIn("动力检查", r["missing"])

    def test_missing_motivation_score(self):
        aar = self.AAR.replace("- 本周动力 7 分\n", "")
        r = profile.check(aar, "c9")
        self.assertIsNone(r["motivation_score"])
        self.assertIn("动力分", profile.render(r))

    def test_out_of_range_score_ignored(self):
        aar = self.AAR.replace("7 分", "77 分")
        self.assertIsNone(profile.check(aar, "c9")["motivation_score"])


if __name__ == "__main__":
    unittest.main()
