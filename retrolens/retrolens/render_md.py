# -*- coding: utf-8 -*-
"""Markdown rendition of the evidence report - the artifact a reviewer reads."""
from __future__ import annotations

from . import metrics as metrics_mod
from . import verify as v


def _esc(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _evidence_cell(claim) -> str:
    parts = []
    for e in claim.evidence:
        mark = "OK" if e["ok"] else ("X" if e["ok"] is False else "?")
        parts.append("`%s` %s %s" % (e["pointer"], mark, e["detail"]))
    if not parts:
        return "—"
    return _esc(" / ".join(parts))[:220]


def coverage(claims: list) -> dict:
    stated = [c for c in claims if not c.is_plan]
    good = [c for c in stated if c.verdict in (v.SUPPORTED, v.PARTIAL)]
    return {
        "stated": len(stated),
        "good": len(good),
        "percent": round(100.0 * len(good) / len(stated), 1) if stated else 0.0,
    }


CN_NUM = "一二三四五六七八九十"


def _section(counter, title):
    counter[0] += 1
    return "## %s、%s" % (CN_NUM[counter[0] - 1], title)


def render(claims: list, ctx: dict, conflicts=None, dups=None) -> str:
    m = metrics_mod.compute(claims, conflicts, dups)
    counts = m["counts"]
    cov = {"stated": m["stated"], "good": round(m["evidence_rate"] * m["anchored"] / 100.0),
           "percent": m["evidence_rate"]}
    lines = []
    lines.append("# 复盘取证报告 · %s" % ctx.get("title", "project"))
    lines.append("")
    lines.append("- 项目：`%s`" % ctx.get("root", ""))
    lines.append("- 文件：%d 个 / %d 行" % (ctx.get("files", 0), ctx.get("loc", 0)))
    lines.append("- 复盘：`%s`" % ctx.get("aar", ""))
    lines.append("- 生成：%s" % ctx.get("generated_at", ""))
    lines.append("- 断言：%d 条（陈述 %d / 计划 %d / 例证 %d）" % (
        len(claims), cov["stated"], counts.get(v.PLAN, 0), counts.get(v.EXAMPLE, 0)))
    lines.append("")
    lines.append("## 一、结论")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("|---|---|")
    lines.append("| 等级 | **%s** |" % m["grade"])
    lines.append("| 证据命中率 | **%.1f%%**（支持+部分 / 有锚点，%d/%d） |" % (
        m["evidence_rate"], sum(1 for c in claims if not c.is_plan and c.verdict in (v.SUPPORTED, v.PARTIAL) and c.has_anchor), m["anchored"]))
    lines.append("| 锚点率 | %.1f%%（有锚点 / 陈述，%d/%d） |" % (
        m["anchor_rate"], m["anchored"], m["stated"]))
    lines.append("| 总体覆盖率 | %.1f%%（支持+部分 / 陈述） |" % m["coverage_percent"])
    lines.append("| 矛盾 | %d |" % counts.get(v.CONTRADICTED, 0))
    lines.append("| 空话 | %d |" % counts.get(v.VAPOR, 0))
    lines.append("| 无证 | %d |" % counts.get(v.UNSUPPORTED, 0))
    lines.append("| 待核 | %d |" % counts.get(v.UNVERIFIABLE, 0))
    lines.append("| 部分 / 支持 | %d / %d |" % (counts.get(v.PARTIAL, 0), counts.get(v.SUPPORTED, 0)))
    lines.append("| 自相矛盾 / 重复 | %d / %d |" % (m["cross_conflicts"], m["duplicates"]))
    lines.append("")
    lines.append("> 证据命中率只统计**给了锚点**的断言：一个锚点都没给的散文不计入分子分母，")
    lines.append("> 但它会压低锚点率。计划是承诺、例证是引文，都不计入任何分母。")
    lines.append("")
    lines.append("## 二、逐条判定")
    lines.append("")
    lines.append("| # | 判定 | 断言 | 证据 |")
    lines.append("|---|---|---|---|")
    for c in claims:
        lines.append("| %s | %s | %s | %s |" % (
            c.id, v.LABEL.get(c.verdict, c.verdict), _esc(c.text)[:90], _evidence_cell(c)))
    lines.append("")

    counter = [2]
    buckets = [
        (v.CONTRADICTED, "需要立刻改写的断言（数字与实测冲突）",
         "这类断言会被读者当成事实，但它与仓库里的实测值不符。先改断言，不要改事实。"),
        (v.VAPOR, "空话（只有形容词，没有可核内容）",
         "不是错，是*没用*。要么补数字，要么删掉。"),
        (v.UNSUPPORTED, "无证（引用了东西但核不上）",
         "检查路径是否写错、行号是否过期、数字口径是否和实测一致。"),
        (v.UNVERIFIABLE, "待核（本机无法判定）",
         "外链默认不发起请求；确实需要时用 --check-urls 人工确认。"),
    ]
    for key, title, hint in buckets:
        rows = [c for c in claims if c.verdict == key]
        if not rows:
            continue
        lines.append(_section(counter, title))
        lines.append("")
        lines.append(hint)
        lines.append("")
        for c in rows:
            lines.append("- **%s**（第 %d 行）%s" % (c.id, c.line, c.text))
            if c.note:
                lines.append("  - %s" % c.note)
        lines.append("")
    if conflicts:
        lines.append(_section(counter, "自相矛盾（同一件事，两个数）"))
        lines.append("")
        lines.append("两句话单看都能对上某个口径，放在一起才暴露。**必有一句是错的**，先决定信哪个。")
        lines.append("")
        for g in conflicts:
            lines.append("- `%s` 出现 %d 个不同取值：%s" % (
                g["fact"], len(g["values"]), " / ".join("%g" % x for x in g["values"])))
            for row in g["rows"]:
                lines.append("  - %s：%g —— %s" % (row["id"], row["value"], row["text"]))
        lines.append("")
    if dups:
        lines.append(_section(counter, "重复断言"))
        lines.append("")
        for d in dups:
            lines.append("- %s 与 %s 内容重复：%s" % (d["first"], d["second"], d["text"]))
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("由 retrolens 生成；每条判定都可用同一条命令复算：`retrolens check`。")
    return "\n".join(lines) + "\n"
