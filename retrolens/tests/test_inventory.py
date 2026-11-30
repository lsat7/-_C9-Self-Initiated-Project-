# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import inventory, util  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_project")


class TestNormPath(unittest.TestCase):
    def test_backslash_and_dot_slash(self):
        self.assertEqual(util.norm_path(".\\src\\calc.py"), "src/calc.py")
        self.assertEqual(util.norm_path("`src/calc.py`"), "src/calc.py")

    def test_trailing_slash_removed(self):
        self.assertEqual(util.norm_path("src/"), "src")


class TestInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv = inventory.scan(DEMO)

    def test_finds_expected_files(self):
        paths = [f.path for f in self.inv.files]
        self.assertIn("src/calc.py", paths)
        self.assertIn("tests/test_calc.py", paths)
        self.assertIn("artifacts/test.log", paths)

    def test_skips_git_dir(self):
        for f in self.inv.files:
            self.assertFalse(f.path.startswith(".git/"))

    def test_line_counts(self):
        info = self.inv.get("src/calc.py")
        self.assertEqual(info.lines, 35)

    def test_basename_fallback_and_exact(self):
        self.assertTrue(self.inv.exact("src/calc.py"))
        self.assertFalse(self.inv.exact("calc.py"))
        self.assertIsNotNone(self.inv.get("calc.py"))

    def test_summary_counts_files(self):
        self.assertEqual(self.inv.summary()["files.count"], 5)

    def test_missing_dir_raises(self):
        with self.assertRaises(FileNotFoundError):
            inventory.scan(os.path.join(DEMO, "nope"))


class TestLineCount(unittest.TestCase):
    def test_count_lines_without_trailing_newline(self):
        self.assertEqual(util.count_lines("a\nb"), 2)
        self.assertEqual(util.count_lines("a\nb\n"), 2)
        self.assertEqual(util.count_lines(""), 0)


if __name__ == "__main__":
    unittest.main()


class TestHiddenDirs(unittest.TestCase):
    def test_github_dir_is_scanned(self):
        import pathlib
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp)
            (p / ".github" / "workflows").mkdir(parents=True)
            (p / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
            (p / "src").mkdir()
            (p / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
            inv = inventory.scan(tmp)
            paths = [f.path for f in inv.files]
            self.assertIn(".github/workflows/ci.yml", paths)
            self.assertIn("src/a.py", paths)
