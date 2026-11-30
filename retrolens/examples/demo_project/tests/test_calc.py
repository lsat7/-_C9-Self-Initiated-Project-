# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from calc import add, sub, mul, div, percent, safe_div  # noqa: E402


class TestCalc(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

    def test_sub(self):
        self.assertEqual(sub(5, 3), 2)

    def test_mul(self):
        self.assertEqual(mul(4, 3), 12)

    def test_div(self):
        self.assertEqual(div(9, 3), 3)

    def test_div_zero(self):
        with self.assertRaises(ValueError):
            div(1, 0)

    def test_percent(self):
        self.assertEqual(percent(1, 4), 25.0)

    def test_safe_div(self):
        self.assertIsNone(safe_div(1, 0))


if __name__ == "__main__":
    unittest.main()
