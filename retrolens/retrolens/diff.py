# -*- coding: utf-8 -*-
"""Compare two check reports: did the writing get better, or just longer?"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

METRIC_KEYS = (
    ("evidence_rate", "证据命中率", "%"),
    ("anchor_rate", "锚点率", "%"),
    ("coverage_percent", "总体覆盖率", "%"),
    ("contradictions", "矛盾", ""),
    ("cross_conflicts", "自相矛盾", ""),
    ("duplicates", "重复断言", ""),
    ("stated", "陈述断言", ""),
    ("evidence_density", "证据密度", ""),
)


def _key(text: str) -> str:
    return re.sub(r"[\s`*_，。；：、,.;:（）()\[\]]+", "", text)[:48]


def compare(old: dict, new: dict) -> dict:
    om, nm = old.get("metrics", {}), new.get("metrics", {})
    metrics = []
    for key, label, unit in METRIC_KEYS:
        before, after = om.get(key, 0), nm.get(key, 0)
        if isinstance(before, float):
            before = round(before, 1)
        if isinstance(after, float):
            after = round(after, 1)
        metrics.append({"key": key, "label": label, "unit": unit,
                        "before": before, "after": after,
                        "delta": round((after or 0) - (before or 0), 2)})

    old_claims = {_key(c["text"]): c for c in old.get("claims", [])}
    new_claims = {_key(c["text"]): c for c in new.get("claims", [])}
    changed, added, dropped = [], [], []
    for k, c in new_claims.items():
        if k not in old_claims:
            added.append({"text": c["text"], "verdict": c["verdict"]})
        elif old_claims[k]["verdict"] != c["verdict"]:
            changed.append({"text": c["text"], "before": old_claims[k]["verdict"],
                            "after": c["verdict"]})
    # 改写过的断言：文本不完全相同，但高度相似 → 视为同一条的修订
    leftovers = [(k, c) for k, c in old_claims.items() if k not in new_claims]
    still_new = [(k, c) for k, c in new_claims.items() if k not in old_claims]
    used = set()
    for nk, nc in still_new:
        best, score = None, 0.0
        for ok, oc in leftovers:
            if ok in used:
                continue
            r = SequenceMatcher(None, ok, nk).ratio()
            if r > score:
                best, score = ok, r
        if best and score >= 0.6:
            used.add(best)
            added = [a for a in added if _key(a["text"]) != nk]
            if old_claims[best]["verdict"] != nc["verdict"]:
                changed.append({"text": nc["text"], "before": old_claims[best]["verdict"],
                                "after": nc["verdict"], "similarity": round(score, 2)})
    dropped = [{"text": c["text"], "verdict": c["verdict"]}
               for k, c in leftovers if k not in used]
    return {"metrics": metrics, "changed": changed, "added": added, "dropped": dropped}


def render(result: dict, old_label: str, new_label: str) -> str:
    lines = ["# 复盘进化对比：%s → %s" % (old_label, new_label), ""]
    lines.append("| 指标 | 之前 | 之后 | 变化 |")
    lines.append("|---|---|---|---|")
    for m in result["metrics"]:
        sign = "+" if m["delta"] > 0 else ""
        lines.append("| %s | %s%s | %s%s | %s%s |" % (
            m["label"], m["before"], m["unit"], m["after"], m["unit"],
            sign, m["delta"]))
    lines.append("")
    if result["changed"]:
        lines.append("## 判定变化")
        lines.append("")
        for c in result["changed"]:
            lines.append("- `%s` → `%s`：%s" % (c["before"], c["after"], c["text"][:70]))
        lines.append("")
    if result["added"]:
        lines.append("## 新增断言（%d 条）" % len(result["added"]))
        lines.append("")
        for c in result["added"][:20]:
            lines.append("- [%s] %s" % (c["verdict"], c["text"][:70]))
        lines.append("")
    if result["dropped"]:
        lines.append("## 删除断言（%d 条）" % len(result["dropped"]))
        lines.append("")
        for c in result["dropped"][:20]:
            lines.append("- [%s] %s" % (c["verdict"], c["text"][:70]))
        lines.append("")
    if not (result["changed"] or result["added"] or result["dropped"]):
        lines.append("断言集合未变化。")
    return "\n".join(lines) + "\n"
