# -*- coding: utf-8 -*-
"""Verdicts. Six buckets, no fuzzy middle ground.

SUPPORTED     每条锚点都核上了
PARTIAL       核上了一部分，另一部分在这台机器上核不了
UNSUPPORTED   引用了文件/目录/提交，但核不上（不存在、行号越界）
CONTRADICTED  数字与实测直接冲突 —— 最严重，通常意味着记错了或编了
UNVERIFIABLE  只有外链、只有游离的数字（3h、35%）、或压根没有锚点
VAPOR         只有形容词，没有任何可核内容
PLAN          归属"下周计划"，是承诺而非陈述，不计入覆盖率
"""
from __future__ import annotations

from . import evidence as ev_mod

SUPPORTED = "SUPPORTED"
PARTIAL = "PARTIAL"
UNSUPPORTED = "UNSUPPORTED"
CONTRADICTED = "CONTRADICTED"
UNVERIFIABLE = "UNVERIFIABLE"
VAPOR = "VAPOR"
PLAN = "PLAN"
EXAMPLE = "EXAMPLE"

ALL = (SUPPORTED, PARTIAL, UNSUPPORTED, CONTRADICTED, UNVERIFIABLE, VAPOR, PLAN, EXAMPLE)
LABEL = {
    SUPPORTED: "支持", PARTIAL: "部分", UNSUPPORTED: "无证",
    CONTRADICTED: "矛盾", UNVERIFIABLE: "待核", VAPOR: "空话", PLAN: "计划",
    EXAMPLE: "例证",
}
ORDER = {k: i for i, k in enumerate(ALL)}


def verdict(claim, items: list) -> str:
    if getattr(claim, "is_example", False):
        return EXAMPLE
    if getattr(claim, "is_plan", False):
        return PLAN
    checkable = [e for e in items if e.checkable]
    fails = [e for e in checkable if not e.ok]
    if any(e.kind == "number" for e in fails):
        return CONTRADICTED
    if fails:
        return UNSUPPORTED
    oks = [e for e in checkable if e.ok]
    unresolved = [e for e in items if e.ok is None]
    weak = [e for e in oks if e.strength == ev_mod.WEAK]
    if oks and (unresolved or weak):
        return PARTIAL
    if oks:
        return SUPPORTED
    if claim.urls and not (claim.paths or claim.hashes):
        return UNVERIFIABLE
    if claim.artifact_anchored:
        return UNSUPPORTED
    if claim.has_anchor:
        # 只有数字（3h、150 条、35%）：这类断言要外部数据才能核，
        # 本机核不了不等于它是假的。
        return UNVERIFIABLE
    return VAPOR if claim.vapor else UNVERIFIABLE


def note_for(claim, items: list, verdict_value: str) -> str:
    if verdict_value == CONTRADICTED:
        bad = [e for e in items if e.checkable and not e.ok and e.kind == "number"]
        return bad[0].detail if bad else "数字与实测冲突"
    if verdict_value == UNSUPPORTED:
        bad = [e for e in items if e.checkable and not e.ok]
        if bad:
            return bad[0].detail
        unknown = [e for e in items if e.ok is None and e.kind == "number"]
        if unknown:
            return unknown[0].detail
        return "引用了内容，但没有可比对的口径"
    if verdict_value == VAPOR:
        return "无数字、无文件、无外链：不可核对"
    if verdict_value == PARTIAL:
        return "部分锚点可核，其余需人工确认"
    if verdict_value == UNVERIFIABLE:
        unknown = [e for e in items if e.ok is None and e.detail]
        if unknown:
            return unknown[0].detail
        return "没有可核锚点"
    return ""


def run(claims: list, inv, root: str, fact_map: dict, git=None, extra_roots=None) -> list:
    for c in claims:
        items = ev_mod.collect(c, inv, root, fact_map, git, extra_roots=extra_roots)
        c.evidence = [e.as_dict() for e in items]
        c.verdict = verdict(c, items)
        c.note = note_for(c, items, c.verdict)
    return claims


def tally(claims: list) -> dict:
    counts = {k: 0 for k in ALL}
    for c in claims:
        counts[c.verdict] = counts.get(c.verdict, 0) + 1
    return counts
