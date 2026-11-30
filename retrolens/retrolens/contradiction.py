# -*- coding: utf-8 -*-
"""Cross-claim checks.

单条断言核完，还有一个更隐蔽的问题：同一份复盘里，同一件事被说了两个数。
两句单看都能对上某个口径，放在一起才暴露——这类矛盾机器不查，人几乎不会发现。
"""
from __future__ import annotations

import re
from collections import defaultdict

FACT_IN_POINTER = re.compile(r"\(([\w.]+)\)\s*$")


def _bound(claim):
    """[(fact_name, value)]：只取真正绑定到事实的数字证据。"""
    out = []
    for e in claim.evidence:
        if e.get("kind") != "number" or e.get("ok") is None:
            continue
        m = FACT_IN_POINTER.search(e.get("pointer") or "")
        if not m:
            continue
        raw = (e.get("pointer") or "").split(" ")[0]
        num = re.match(r"(-?\d+(?:\.\d+)?)", raw)
        if num:
            out.append((m.group(1), float(num.group(1))))
    return out


def find(claims: list) -> list:
    """Return groups where one fact is quoted with different values."""
    buckets = defaultdict(list)
    for c in claims:
        if c.is_plan or c.is_example:
            continue
        for fact, value in _bound(c):
            buckets[fact].append((c, value))
    conflicts = []
    for fact, rows in buckets.items():
        values = sorted({v for _, v in rows})
        if len(values) < 2:
            continue
        conflicts.append({
            "fact": fact,
            "values": values,
            "rows": [{"id": c.id, "value": v, "text": c.text[:80]} for c, v in rows],
        })
    return sorted(conflicts, key=lambda x: x["fact"])


def duplicates(claims: list) -> list:
    """Same statement written twice (normalised), usually a copy-paste slip."""
    seen, dups = {}, []
    for c in claims:
        if c.is_plan or c.is_example:
            continue
        key = re.sub(r"[\s`*_，。；：、,.;:]+", "", c.text)[:40]
        if len(key) < 8:
            continue
        if key in seen:
            dups.append({"first": seen[key], "second": c.id, "text": c.text[:80]})
        else:
            seen[key] = c.id
    return dups
