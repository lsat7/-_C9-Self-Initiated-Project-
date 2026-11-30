# -*- coding: utf-8 -*-
"""Regression harness: run retrolens over a list of real retrospectives.

Not a unit test - a *corpus* runner. The point is to see what the rules do
to writing that was produced before the tool existed, and to catch rules
that only work on the demo fixture.

Usage:
    python tools/regress.py tools/corpora.json [--md out.md]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from retrolens import claims as claims_mod, facts as facts_mod  # noqa: E402
from retrolens import git_evidence, inventory, metrics, util, verify  # noqa: E402


def run_one(entry):
    project = entry["project"]
    inv = inventory.scan(project)
    git = git_evidence.GitHistory(inv.root)
    fm = facts_mod.merge(facts_mod.from_inventory(inv), git.facts())
    log = facts_mod.discover_test_log(inv)
    if log:
        fm = facts_mod.merge(fm, facts_mod.from_test_log(util.read_text(os.path.join(inv.root, log))))
    items = claims_mod.split_claims(util.read_text(entry["aar"]))
    verify.run(items, inv, inv.root, fm, git=git, extra_roots=entry.get("roots") or None)
    m = metrics.compute(items)
    return inv, items, m


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("corpora")
    ap.add_argument("--md")
    args = ap.parse_args(argv)
    entries = json.load(open(args.corpora, encoding="utf-8"))

    rows = []
    for e in entries:
        try:
            inv, items, m = run_one(e)
        except Exception as exc:  # 语料是外部的，坏一条不能拖垮整轮
            rows.append((e["name"], "ERROR", str(exc)[:60], "", "", "", "", ""))
            continue
        rows.append((e["name"], m["grade"], m["evidence_rate"], m["anchor_rate"],
                     m["coverage_percent"], m["contradictions"],
                     m["counts"].get(verify.VAPOR, 0), "%d/%d" % (m["anchored"], m["stated"])))

    head = "| 语料 | 等级 | 证据命中率 | 锚点率 | 总体覆盖率 | 矛盾 | 空话 | 有锚点/陈述 |"
    sep = "|---|---|---|---|---|---|---|---|"
    lines = [head, sep]
    for r in rows:
        if r[1] == "ERROR":
            lines.append("| %s | ERROR | %s |  |  |  |  |  |" % (r[0], r[2]))
        else:
            lines.append("| %s | %s | %.1f%% | %.1f%% | %.1f%% | %d | %d | %s |" % r)
    text = "\n".join(lines)
    print(text)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
