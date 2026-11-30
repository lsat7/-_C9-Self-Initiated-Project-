# -*- coding: utf-8 -*-
"""Command line entry point. Thin: every command is a thin wrapper over the
library so the same logic can be imported by a CI job or a notebook."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__, claims as claims_mod, facts as facts_mod
from . import contradiction, diff as diff_mod, git_evidence, inventory, metrics as metrics_mod
from . import profile as profile_mod, render_html, render_md, util, verify


def _dump(obj, path=None):
    text = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False)
    if path:
        util.ensure_dir(path)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        return path
    return text


def _load_md(path):
    if not path:
        return ""
    return util.read_text(path)


def build_parser():
    p = argparse.ArgumentParser(
        prog="retrolens",
        description="把复盘（AAR）里的断言钉到文件 / 代码行 / 提交 / 事实上。",
    )
    p.add_argument("--version", action="version", version="retrolens %s" % __version__)
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("scan", help="扫描项目，输出文件清单与统计")
    s.add_argument("project")
    s.add_argument("--json", dest="json_out")
    s.add_argument("--with-hash", action="store_true", help="计算每个文件的 SHA-256")

    c = sub.add_parser("claims", help="从复盘 Markdown 中抽取断言")
    c.add_argument("aar")
    c.add_argument("--json", dest="json_out")

    f = sub.add_parser("facts", help="列出可复算的事实（文件/git/测试）")
    f.add_argument("project")
    f.add_argument("--test-log", dest="test_log")
    f.add_argument("--extra", help="额外的实测事实 JSON")
    f.add_argument("--json", dest="json_out")

    d = sub.add_parser("diff", help="对比两份 check 报告（进化了多少）")
    d.add_argument("old")
    d.add_argument("new")
    d.add_argument("--md", dest="md_out")

    pr = sub.add_parser("profile", help="检查 AAR 的模板结构是否完整")
    pr.add_argument("aar")
    pr.add_argument("--template", default="c9", choices=sorted(profile_mod.TEMPLATES))
    pr.add_argument("--json", dest="json_out")

    k = sub.add_parser("check", help="抽取断言并逐条核对证据")
    k.add_argument("project")
    k.add_argument("--aar", required=True, help="复盘 Markdown 路径")
    k.add_argument("--json", dest="json_out")
    k.add_argument("--md", dest="md_out", help="把取证报告写成 Markdown")
    k.add_argument("--html", dest="html_out", help="把取证报告写成单文件 HTML")
    k.add_argument("--fail-under", type=float, default=None,
                   help="覆盖率低于该值(0-100)时退出码为 1")
    k.add_argument("--fail-on-contradiction", action="store_true",
                   help="出现矛盾断言时退出码为 1")
    k.add_argument("--fail-on-conflict", action="store_true",
                   help="同一事实出现两个数时退出码为 1")
    k.add_argument("--test-log", dest="test_log")
    k.add_argument("--extra", help="额外的实测事实 JSON")
    k.add_argument("--root", action="append", default=None,
                   help="补充证据根（可重复）：AAR 引用了别的目录时用")
    return p


def _gather(project, test_log=None, extra=None):
    inv = inventory.scan(project)
    git = git_evidence.GitHistory(inv.root)
    fact_map = facts_mod.merge(facts_mod.from_inventory(inv), git.facts())
    log = test_log or facts_mod.discover_test_log(inv)
    if log:
        path = log if os.path.isabs(log) else os.path.join(inv.root, log)
        if os.path.isfile(path):
            fact_map = facts_mod.merge(fact_map,
                                       facts_mod.from_test_log(util.read_text(path)))
            fact_map["tests.source"] = os.path.relpath(path, inv.root).replace(os.sep, "/")
    if extra:
        fact_map = facts_mod.merge(fact_map, facts_mod.load_extra(extra))
    return inv, fact_map, git


def _report(claims, inv, fact_map, aar_path, conflicts=None, dups=None):
    m = metrics_mod.compute(claims, conflicts, dups)
    return {
        "schema": "retrolens.report/1",
        "generated_at": inv.generated_at,
        "project": {"root": inv.root, "files": inv.summary()["files.count"],
                    "loc": inv.summary()["loc.total"]},
        "aar": os.path.abspath(aar_path),
        "facts": fact_map,
        "metrics": m,
        "conflicts": conflicts or [],
        "duplicates": dups or [],
        "claims": [c.as_dict() for c in claims],
    }


def cmd_scan(args):
    inv = inventory.scan(args.project, with_hash=args.with_hash)
    summary = inv.summary()
    if args.json_out:
        _dump(inventory.to_dict(inv), args.json_out)
    print("root      : %s" % inv.root)
    print("files     : %d" % summary["files.count"])
    print("bytes     : %d" % summary["files.bytes"])
    print("lines     : %d" % summary["loc.total"])
    top = list(summary["files.by_ext"].items())[:8]
    print("by ext    : %s" % ", ".join("%s=%d" % kv for kv in top))
    if inv.skipped:
        print("skipped   : %d" % len(inv.skipped))
    if args.json_out:
        print("written   : %s" % args.json_out)
    return 0


def cmd_claims(args):
    text = _load_md(args.aar)
    items = claims_mod.split_claims(text)
    st = claims_mod.stats(items)
    if args.json_out:
        _dump({"schema": "retrolens.claims/1", "source": os.path.abspath(args.aar),
               "stats": st, "claims": [c.as_dict() for c in items]}, args.json_out)
    print("%-4s %-11s %-5s %s" % ("ID", "KIND", "ANCH", "TEXT"))
    for c in items:
        anchor = sum([len(c.paths), len(c.hashes), len(c.urls), len(c.numbers)])
        body = c.text if len(c.text) <= 68 else c.text[:67] + "…"
        print("%-4s %-11s %-5d %s" % (c.id, c.kind, anchor, body))
    print("\nclaims=%d  with_anchor=%d" % (st["claims.count"], st["claims.with_anchor"]))
    return 0


def cmd_facts(args):
    inv, fact_map, git = _gather(args.project, args.test_log, args.extra)
    print("git       : %s" % (
        "%d commits (%s -> %s)" % (len(git.commits), git.commits[-1]["date"], git.commits[0]["date"])
        if git.available else "未检测到（%s）" % git.error))
    print("%-18s %s" % ("FACT", "VALUE"))
    for k, v in facts_mod.describe(fact_map):
        print("%-18s %s" % (k, v))
    if args.json_out:
        _dump({"schema": "retrolens.facts/1", "facts": fact_map}, args.json_out)
        print("written   : %s" % args.json_out)
    return 0


def cmd_check(args):
    inv, fact_map, git = _gather(args.project, args.test_log, args.extra)
    items = claims_mod.split_claims(_load_md(args.aar))
    if not items:
        print("error: 没有从 %s 中抽到任何断言" % args.aar, file=sys.stderr)
        return 2
    verify.run(items, inv, inv.root, fact_map, git=git, extra_roots=args.root)
    conflicts = contradiction.find(items)
    dups = contradiction.duplicates(items)
    report = _report(items, inv, fact_map, args.aar, conflicts, dups)
    md = render_md.render(items, {
        "title": os.path.basename(inv.root),
        "root": inv.root,
        "files": report["project"]["files"],
        "loc": report["project"]["loc"],
        "aar": os.path.relpath(os.path.abspath(args.aar), inv.root).replace(os.sep, "/"),
        "generated_at": inv.generated_at,
    }, conflicts, dups)
    m = report["metrics"]
    counts = m["counts"]
    print("project   : %s (%d files)" % (inv.root, report["project"]["files"]))
    print("claims    : %d stated / %d plan" % (m["stated"], m["plan"]))
    print("evidence  : %.1f%%（%d/%d 有锚点的断言核上了）  anchor: %.1f%%  grade: %s" % (
        m["evidence_rate"],
        sum(1 for c in items if not c.is_plan and c.has_anchor
            and c.verdict in (verify.SUPPORTED, verify.PARTIAL)),
        m["anchored"], m["anchor_rate"], m["grade"]))
    print("overall   : %.1f%%（支持+部分 / 陈述）  vapor: %d  conflicts: %d" % (
        m["coverage_percent"], counts.get(verify.VAPOR, 0), m["cross_conflicts"]))
    print("verdicts  : " + "  ".join("%s=%d" % (k, counts[k]) for k in verify.ALL if counts[k]))
    for c in items:
        if c.verdict in (verify.CONTRADICTED, verify.VAPOR):
            print("  [%s] %s %s" % (verify.LABEL[c.verdict], c.id, c.text[:60]))
    for g in conflicts:
        print("  [冲突] %s 出现 %d 个取值：%s" % (
            g["fact"], len(g["values"]), " / ".join("%g" % x for x in g["values"])))
    if args.md_out:
        util.ensure_dir(args.md_out)
        with open(args.md_out, "w", encoding="utf-8") as fh:
            fh.write(md)
        print("report    : %s" % args.md_out)
    if args.html_out:
        util.ensure_dir(args.html_out)
        with open(args.html_out, "w", encoding="utf-8") as fh:
            fh.write(render_html.render(items, {
                "title": os.path.basename(inv.root), "root": inv.root,
                "files": report["project"]["files"], "loc": report["project"]["loc"],
                "aar": os.path.relpath(os.path.abspath(args.aar), inv.root).replace(os.sep, "/"),
                "generated_at": inv.generated_at,
            }, conflicts, dups))
        print("html      : %s" % args.html_out)
    if args.json_out:
        _dump(report, args.json_out)
        print("json      : %s" % args.json_out)

    failed = False
    if args.fail_under is not None and m["evidence_rate"] < args.fail_under:
        print("gate      : FAIL (evidence %.1f%% < %.1f%%)" % (
            m["evidence_rate"], args.fail_under))
        failed = True
    if args.fail_on_contradiction and counts.get(verify.CONTRADICTED, 0) > 0:
        print("gate      : FAIL (%d contradiction)" % counts[verify.CONTRADICTED])
        failed = True
    if args.fail_on_conflict and conflicts:
        print("gate      : FAIL (%d cross-claim conflict)" % len(conflicts))
        failed = True
    if args.fail_under is not None or args.fail_on_contradiction or args.fail_on_conflict:
        print("gate      : %s" % ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


def cmd_diff(args):
    old = json.load(open(args.old, encoding="utf-8"))
    new = json.load(open(args.new, encoding="utf-8"))
    result = diff_mod.compare(old, new)
    text = diff_mod.render(result, os.path.basename(args.old), os.path.basename(args.new))
    print(text)
    if args.md_out:
        util.ensure_dir(args.md_out)
        with open(args.md_out, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 0


def cmd_profile(args):
    result = profile_mod.check(_load_md(args.aar), args.template)
    print(profile_mod.render(result))
    if args.json_out:
        _dump(result, args.json_out)
    return 0 if result["complete"] else 1


HANDLERS = {
    "scan": cmd_scan,
    "claims": cmd_claims,
    "facts": cmd_facts,
    "check": cmd_check,
    "diff": cmd_diff,
    "profile": cmd_profile,
}


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 2
    try:
        return HANDLERS[args.cmd](args)
    except FileNotFoundError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
