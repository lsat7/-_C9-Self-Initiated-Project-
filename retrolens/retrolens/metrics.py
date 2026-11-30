# -*- coding: utf-8 -*-
"""Metrics that make two retrospectives comparable.

Every number here is derived from verdicts, and verdicts are derived from
recomputable evidence. So a score can always be argued with by pointing at
a specific claim - which is the only kind of score worth having.
"""
from __future__ import annotations

from . import verify as v

_ORDER = ("A", "B", "C", "D")


def compute(claims: list, conflicts: list = None, dups: list = None) -> dict:
    counts = v.tally(claims)
    stated = [c for c in claims if not c.is_plan and not c.is_example]
    plan = [c for c in claims if c.is_plan]
    example = [c for c in claims if c.is_example]
    good = [c for c in stated if c.verdict in (v.SUPPORTED, v.PARTIAL)]
    anchored = [c for c in stated if c.artifact_anchored or any(
        e.get("kind") == "number" and e.get("ok") is not None for e in c.evidence)]
    good_anchored = [c for c in anchored if c.verdict in (v.SUPPORTED, v.PARTIAL)]
    checked = [c for c in stated if any(e.get("ok") is not None for e in c.evidence)]
    evidence_items = sum(len([e for e in c.evidence if e.get("ok") is not None]) for c in stated)

    def rate(part, whole):
        return round(100.0 * part / whole, 1) if whole else 0.0

    evidence_rate = rate(len(good_anchored), len(anchored))
    anchor_rate = rate(len(anchored), len(stated))
    coverage = rate(len(good), len(stated))
    return {
        "claims": len(claims),
        "stated": len(stated),
        "plan": len(plan),
        "example": len(example),
        "counts": counts,
        "anchored": len(anchored),
        "evidence_rate": evidence_rate,
        "anchor_rate": anchor_rate,
        "coverage_percent": coverage,
        "vapor_rate": rate(counts.get(v.VAPOR, 0), len(stated)),
        "evidence_density": round(evidence_items / len(stated), 2) if stated else 0.0,
        "contradictions": counts.get(v.CONTRADICTED, 0),
        "checked_claims": len(checked),
        "cross_conflicts": len(conflicts or []),
        "duplicates": len(dups or []),
        "grade": grade(evidence_rate, counts.get(v.CONTRADICTED, 0), len(anchored)),
    }


def grade(evidence_rate: float, contradictions: int, anchored: int = None) -> str:
    """等级看两件事：给了锚点的话核上了多少（真），有多少话给了锚点（可核）。

    只用"覆盖率"会误伤老老实实写叙述的人：复盘本来就以散文为主。
    所以主指标改成 evidence_rate，并用 anchor_rate 设下限——
    全是形容词的复盘同样拿不到 A。
    """
    if anchored is not None and anchored < 3:
        return "N/A"  # 样本太小：一条两条款不上等级
    if evidence_rate >= 90 and contradictions == 0:
        base = "A"
    elif evidence_rate >= 75 and contradictions <= 2:
        base = "B"
    elif evidence_rate >= 50 and contradictions <= 5:
        base = "C"
    else:
        base = "D"
    if contradictions == 0:
        cap = "A"
    elif contradictions <= 2:
        cap = "B"
    elif contradictions <= 5:
        cap = "C"
    else:
        cap = "D"
    return _ORDER[max(_ORDER.index(base), _ORDER.index(cap))]
