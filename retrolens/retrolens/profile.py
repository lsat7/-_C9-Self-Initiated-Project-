# -*- coding: utf-8 -*-
"""AAR template compliance.

结构检查很便宜，但漏掉一节就是漏掉一次复盘的核心问题。C9 的模板里
"动力检查"最容易漏——恰恰是自驱项目最早亮红灯的地方。
"""
from __future__ import annotations

import re

TEMPLATES = {
    "c9": [
        ("做了什么", ("做了什么", "本周产出", "产出")),
        ("哪些有效", ("有效", "起作用")),
        ("哪些无效", ("无效", "失败")),
        ("动力检查", ("动力",)),
        ("下周计划", ("下周", "计划", "next")),
    ],
    "c8": [
        ("目标与预期", ("目标", "预期")),
        ("实际结果", ("实际", "结果")),
        ("偏差分析", ("偏差", "差距")),
        ("下周计划", ("下周", "计划")),
    ],
    "generic": [
        ("做了什么", ("做了什么", "产出")),
        ("有效 / 无效", ("有效", "无效")),
        ("下一步", ("下周", "计划", "下一步")),
    ],
}

MOTIVATION = re.compile(r"动力[^\n]{0,24}?(\d{1,2})(?:\s*/\s*10|\s*分)?")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s*(.+?)\s*$", re.M)


def headings(markdown: str) -> list:
    return [m.group(1) for m in HEADING.finditer(markdown)]


def check(markdown: str, template: str = "c9") -> dict:
    heads = headings(markdown)
    body = markdown
    rows = []
    for name, words in TEMPLATES.get(template, TEMPLATES["generic"]):
        hit = any(any(w.lower() in h.lower() for w in words) for h in heads)
        rows.append({"section": name, "found": hit})
    missing = [r["section"] for r in rows if not r["found"]]
    motivation = MOTIVATION.search(body)
    score = int(motivation.group(1)) if motivation else None
    if score is not None and not (1 <= score <= 10):
        score = None
    return {
        "template": template,
        "sections": rows,
        "missing": missing,
        "motivation_score": score,
        "complete": not missing,
    }


def render(result: dict) -> str:
    lines = ["# AAR 模板检查（%s）" % result["template"], ""]
    lines.append("| 必需章节 | 是否找到 |")
    lines.append("|---|---|")
    for r in result["sections"]:
        lines.append("| %s | %s |" % (r["section"], "有" if r["found"] else "**缺**"))
    lines.append("")
    if result["motivation_score"] is None:
        lines.append("- 动力分：**未填写**（模板要求 1–10 的分数）")
    else:
        lines.append("- 动力分：%d / 10" % result["motivation_score"])
    lines.append("- 结论：%s" % ("结构完整" if result["complete"] else "缺 %d 节" % len(result["missing"])))
    return "\n".join(lines) + "\n"
