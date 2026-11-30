# -*- coding: utf-8 -*-
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import facts as F, git_evidence  # noqa: E402

HAS_GIT = shutil.which("git") is not None


def make_repo(path, commits=3):
    os.makedirs(path, exist_ok=True)
    env = dict(os.environ)
    env.update({"GIT_AUTHOR_NAME": "lsa", "GIT_AUTHOR_EMAIL": "lsa@example.com",
                "GIT_COMMITTER_NAME": "lsa", "GIT_COMMITTER_EMAIL": "lsa@example.com"})
    run = lambda *a: subprocess.run(["git"] + list(a), cwd=path, env=env, check=True,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run("init", "-b", "main")
    for i in range(commits):
        with open(os.path.join(path, "f%d.txt" % i), "w", encoding="utf-8") as fh:
            fh.write("line\n")
        run("add", "-A")
        run("commit", "-m", "commit %d" % i)


@unittest.skipUnless(HAS_GIT, "git not installed")
class TestGitHistory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        make_repo(self.tmp, 3)
        self.git = git_evidence.GitHistory(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_counts_commits(self):
        self.assertTrue(self.git.available)
        self.assertEqual(len(self.git.commits), 3)
        self.assertEqual(self.git.facts()["git.commits"], 3)

    def test_find_commit_by_prefix(self):
        sha = self.git.commits[0]["sha"]
        self.assertIsNotNone(self.git.find_commit(sha[:8]))
        self.assertIsNone(self.git.find_commit("deadbeef"))

    def test_subject_recorded(self):
        subjects = [c["subject"] for c in self.git.commits]
        self.assertIn("commit 2", subjects)

    def test_non_repo_degrades(self):
        tmp = tempfile.mkdtemp()
        try:
            g = git_evidence.GitHistory(tmp)
            self.assertFalse(g.available)
            self.assertEqual(g.facts(), {})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestTestLogParsing(unittest.TestCase):
    def test_unittest_ok(self):
        f = F.from_test_log("Ran 49 tests in 0.12s\n\nOK\n")
        self.assertEqual((f["tests.count"], f["tests.passed"], f["tests.failed"]), (49, 49, 0))

    def test_unittest_failed(self):
        f = F.from_test_log("Ran 20 tests in 0.5s\n\nFAILED (failures=2, errors=1)\n")
        self.assertEqual(f["tests.passed"], 17)
        self.assertEqual(f["tests.failed"], 3)

    def test_pytest(self):
        f = F.from_test_log("12 passed, 1 failed in 0.44s\n")
        self.assertEqual((f["tests.passed"], f["tests.count"]), (12, 13))

    def test_coverage_from_total_line(self):
        f = F.from_test_log("Name Stmts Miss Cover\nTOTAL 120 9 93%\n")
        self.assertEqual(f["coverage.percent"], 93.0)

    def test_unknown_text(self):
        self.assertEqual(F.from_test_log("no numbers here"), {})


class TestExtraFacts(unittest.TestCase):
    def test_load_extra_filters_objects(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump({"coverage.percent": 91.5, "note": "x", "bad": {"a": 1}}, fh)
            path = fh.name
        try:
            data = F.load_extra(path)
            self.assertEqual(data["coverage.percent"], 91.5)
            self.assertNotIn("bad", data)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
