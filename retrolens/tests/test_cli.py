# -*- coding: utf-8 -*-
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from retrolens import cli  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_project")
AAR = os.path.join(ROOT, "examples", "demo_AAR.md")


def run(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = cli.main(argv)
    return code, buf.getvalue()


class TestScanCli(unittest.TestCase):
    def test_scan_prints_summary(self):
        code, out = run(["scan", DEMO])
        self.assertEqual(code, 0)
        self.assertIn("files     : 5", out)

    def test_scan_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "inv.json")
            code, _ = run(["scan", DEMO, "--json", dest])
            self.assertEqual(code, 0)
            with open(dest, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(data["schema"], "retrolens.inventory/1")
            self.assertEqual(data["summary"]["files.count"], 5)

    def test_missing_project_returns_2(self):
        code, _ = run(["scan", os.path.join(DEMO, "nope")])
        self.assertEqual(code, 2)


class TestClaimsCli(unittest.TestCase):
    def test_claims_table(self):
        code, out = run(["claims", AAR])
        self.assertEqual(code, 0)
        self.assertIn("C01", out)
        self.assertIn("claims=", out)

    def test_claims_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "claims.json")
            run(["claims", AAR, "--json", dest])
            with open(dest, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertTrue(data["claims"])
            self.assertIn("kind", data["claims"][0])

    def test_no_command_returns_2(self):
        code, out = run([])
        self.assertEqual(code, 2)
        self.assertIn("usage", out.lower())


if __name__ == "__main__":
    unittest.main()


class TestCheckCli(unittest.TestCase):
    def test_check_gate_fails(self):
        code, out = run(["check", DEMO, "--aar", AAR, "--fail-under", "80"])
        self.assertEqual(code, 1)
        self.assertIn("gate      : FAIL", out)

    def test_check_writes_md_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = os.path.join(tmp, "r.md")
            js = os.path.join(tmp, "r.json")
            code, _ = run(["check", DEMO, "--aar", AAR, "--md", md, "--json", js])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.getsize(md) > 500)
            with open(js, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(data["schema"], "retrolens.report/1")
            self.assertEqual(sum(data["metrics"]["counts"].values()),
                             data["metrics"]["claims"])

    def test_check_without_claims_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = os.path.join(tmp, "empty.md")
            with open(empty, "w", encoding="utf-8") as fh:
                fh.write("# 只有标题\n")
            code, _ = run(["check", DEMO, "--aar", empty])
            self.assertEqual(code, 2)
