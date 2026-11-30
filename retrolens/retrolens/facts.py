# -*- coding: utf-8 -*-
"""Facts: the numbers a claim can be checked against.

A fact is only produced when it can be recomputed by a reviewer with one
command. Anything softer (an opinion, an estimate, a feeling) never becomes
a fact, and the claim relying on it stays unsupported - which is the point.
"""
from __future__ import annotations

import re

from . import inventory as inv_mod

UNIT_FILE = re.compile(r"文件|files?\b", re.I)
UNIT_TEST = re.compile(r"测试|用例|断言|tests?|cases?", re.I)
UNIT_COMMIT = re.compile(r"提交|commits?", re.I)
UNIT_LINE = re.compile(r"代码|行|lines?", re.I)
UNIT_COVER = re.compile(r"覆盖|coverage", re.I)
# 出现这些词时，数量很可能是"某个子集"而不是全项目，不能拿去和全局事实比
SUBSET_HINT = re.compile(r"python|模块|脚本|子目录|子集|部分|其中|该目录|这一版", re.I)


def from_inventory(inv: "inv_mod.Inventory") -> dict:
    s = inv.summary()
    return {
        "files.count": s["files.count"],
        "files.bytes": s["files.bytes"],
        "loc.total": s["loc.total"],
    }


def merge(*dicts) -> dict:
    out = {}
    for d in dicts:
        if d:
            out.update({k: v for k, v in d.items() if v is not None})
    return out


def resolve_number(text: str, number: dict, facts: dict, local_lines: int = None):
    """Map a number in prose onto a fact. Returns (fact_name, value, note).

    中文的单字量词（行/个/次）到处出现在别的词里（"可执行"里有"行"，
    "百分比"里有"分"），所以这里**以量词本身为主、以邻近名词为辅**，
    而不是全文搜关键词。宁可返回"口径不明"让断言判待核，也不要把
    一个诚实的作者判成矛盾——错误指控比漏判更毁工具的可信度。
    """
    at = number.get("at")
    at = at if isinstance(at, int) else 0
    unit = (number.get("unit") or "").lower()
    win = text[max(0, at - 8):at + 8]

    def near(rx, span=6):
        return bool(rx.search(text[max(0, at - span):at + span]))

    if unit == "%":
        if near(UNIT_COVER):
            if "coverage.percent" in facts:
                return "coverage.percent", facts["coverage.percent"], ""
            return None, None, "未采集覆盖率口径"
        return None, None, "百分比口径不明（不是覆盖率）"

    if unit in ("行", "line", "lines"):
        if local_lines is not None:
            return "file.lines", local_lines, ""
        before = text[max(0, at - 3):at]
        after = text[at:at + 4]
        if not (re.search(r"共|总|累计|合计|全项目", before) or "代码" in after):
            return None, None, "口径不明：未说明是单个文件还是全项目行数"
        if "loc.total" in facts:
            return "loc.total", facts["loc.total"], ""
        return None, None, "无行数事实"

    if unit in ("次", "commit", "commits"):
        if near(UNIT_COMMIT) or unit != "次":
            if "git.commits" in facts:
                return "git.commits", facts["git.commits"], ""
            return None, None, "未采集 git 历史"
        return None, None, "'次'没有指明是提交次数"

    if unit in ("个", "条", "份", "项", "file", "files", "test", "tests", "case", "cases"):
        if SUBSET_HINT.search(text[max(0, at - 12):at + 10]):
            return None, None, "疑似子集口径（模块/脚本/其中…），需人工确认"
        if near(UNIT_TEST):
            if "tests.passed" in facts:
                return "tests.passed", facts["tests.passed"], ""
            if "tests.count" in facts:
                return "tests.count", facts["tests.count"], ""
            return None, None, "未找到测试日志"
        if near(UNIT_FILE):
            # 文件总数只有在"这一批就是全部"时才比：共/交付物/项目/全部
            if not re.search(r"共|总|全部|整个|项目|交付物|合计|全量", text[max(0, at - 8):at + 8]):
                return None, None, "未说明是否为全部文件，需人工确认"
            if "files.count" in facts:
                return "files.count", facts["files.count"], ""
            return None, None, "无文件事实"
        if near(UNIT_COMMIT):
            if "git.commits" in facts:
                return "git.commits", facts["git.commits"], ""
            return None, None, "未采集 git 历史"
        return None, None, "无法判断这个数量的口径"

    return None, None, "该数字没有可比对的口径"


def compare(claimed: float, actual) -> tuple:
    """(ok, detail). Counts must match exactly; ratios allow 0.5pp slop."""
    if actual is None:
        return None, "无实测值"
    if isinstance(actual, float):
        ok = abs(claimed - actual) <= 0.5
        return ok, "声称 %s / 实测 %s" % (_fmt(claimed), _fmt(actual))
    ok = int(round(claimed)) == int(actual)
    return ok, "声称 %s / 实测 %s" % (_fmt(claimed), _fmt(actual))


def _fmt(v) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


# --------------------------------------------------------------------------
# 测试日志与外部事实
# --------------------------------------------------------------------------
RE_RAN = re.compile(r"Ran (\d+) tests? in")
RE_FAILED = re.compile(r"FAILED \(([^)]*)\)")
RE_PYTEST_PASSED = re.compile(r"(\d+) passed")
RE_PYTEST_FAILED = re.compile(r"(\d+) failed")
RE_COVER_TOTAL = re.compile(r"^TOTAL\s+.*?(\d+(?:\.\d+)?)%\s*$", re.M)
RE_COVER_SIMPLE = re.compile(r"(?:coverage|覆盖率)[^\d%]{0,12}(\d+(?:\.\d+)?)\s*%", re.I)

LOG_NAME = re.compile(r"(^|/)(test|tests|unittest|pytest|ci)[^/]*\.(log|txt)$", re.I)


def from_test_log(text: str) -> dict:
    """Parse unittest / pytest text output into facts. Returns {} if unknown."""
    out = {}
    ran = RE_RAN.search(text)
    if ran:
        count = int(ran.group(1))
        failed = RE_FAILED.search(text)
        if failed:
            detail = failed.group(1)
            bad = 0
            for key in ("failures", "errors"):
                m = re.search(key + r"=(\d+)", detail)
                if m:
                    bad += int(m.group(1))
            out["tests.count"] = count
            out["tests.failed"] = bad
            out["tests.passed"] = max(0, count - bad)
        else:
            out["tests.count"] = count
            out["tests.passed"] = count
            out["tests.failed"] = 0
    else:
        p = RE_PYTEST_PASSED.search(text)
        if p:
            out["tests.passed"] = int(p.group(1))
            f = RE_PYTEST_FAILED.search(text)
            out["tests.failed"] = int(f.group(1)) if f else 0
            out["tests.count"] = out["tests.passed"] + out["tests.failed"]
    cov = RE_COVER_TOTAL.search(text) or RE_COVER_SIMPLE.search(text)
    if cov:
        out["coverage.percent"] = float(cov.group(1))
    return out


def discover_test_log(inv) -> str:
    """Pick the most credible test log in the project, if any."""
    best = None
    for f in inv.files:
        if LOG_NAME.search(f.path):
            score = 2 if f.path.startswith("artifacts/") else 1
            if best is None or score > best[0]:
                best = (score, f.path)
    return best[1] if best else None


def load_extra(path: str) -> dict:
    """Merge measured facts a tool cannot infer (e.g. coverage) from JSON."""
    import json
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("facts file must be a JSON object")
    clean = {}
    for k, v in data.items():
        if isinstance(v, (int, float, str, bool)) or v is None:
            clean[str(k)] = v
    return clean


def describe(fact_map: dict) -> list:
    """Human-readable rows for the `facts` command."""
    rows = []
    for k in sorted(fact_map):
        v = fact_map[k]
        if isinstance(v, list):
            v = ", ".join(str(x) for x in v)
        rows.append((k, str(v)))
    return rows
