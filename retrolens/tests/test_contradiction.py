# -*- coding: utf-8 -*-
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import claims as C, contradiction, facts as F, inventory, verify as V  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_project")


def check(md):
    inv = inventory.scan(DEMO)
    items = C.split_claims(md)
    V.run(items, inv, inv.root, F.from_inventory(inv))
    return items


class TestCrossConflicts(unittest.TestCase):
    def test_two_values_for_one_fact(self):
        items = check("- 交付物共 5 个文件\n- 全部交付物一共 7 个文件\n")
        groups = contradiction.find(items)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["fact"], "files.count")
        self.assertEqual(groups[0]["values"], [5.0, 7.0])
        self.assertEqual(len(groups[0]["rows"]), 2)

    def test_same_value_is_not_a_conflict(self):
        items = check("- 交付物共 5 个文件\n- 全部文件一共 5 个\n")
        self.assertEqual(contradiction.find(items), [])

    def test_plan_claims_ignored(self):
        items = check("- 交付物共 5 个文件\n\n## 下周计划\n\n- 目标交付物共 9 个文件\n")
        self.assertEqual(contradiction.find(items), [])

    def test_no_numbers_no_conflict(self):
        items = check("- 交付了 `src/calc.py`\n- 又改了一遍\n")
        self.assertEqual(contradiction.find(items), [])


class TestDuplicates(unittest.TestCase):
    def test_duplicate_detected(self):
        items = check("- 修复了除零崩溃并且补了测试\n- 修复了除零崩溃，并且补了测试\n")
        self.assertEqual(len(contradiction.duplicates(items)), 1)

    def test_distinct_claims_not_flagged(self):
        items = check("- 修复了除零崩溃并补了测试\n- 重写了报告模板的结构\n")
        self.assertEqual(contradiction.duplicates(items), [])


class TestVaporLexicon(unittest.TestCase):
    def test_more_markers(self):
        for text in ("- 基本完成了核心功能\n", "- 效果不错，协作比较顺畅\n",
                     "- 整体流畅，质量提升明显\n"):
            c = C.split_claims(text)[0]
            self.assertTrue(c.vapor, text)

    def test_number_disarms_vapor(self):
        c = C.split_claims("- 基本完成，交付了 12 个模块\n")[0]
        self.assertFalse(c.vapor)


if __name__ == "__main__":
    unittest.main()
