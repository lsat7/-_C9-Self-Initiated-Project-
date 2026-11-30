# -*- coding: utf-8 -*-
"""Single-file HTML report: no CDN, no JS, opens offline in any browser."""
from __future__ import annotations

import html

from . import metrics as metrics_mod
from . import verify as v

COLORS = {
    v.SUPPORTED: "#2f7d5d", v.PARTIAL: "#7a8f3a", v.UNSUPPORTED: "#b1741a",
    v.CONTRADICTED: "#b3352c", v.UNVERIFIABLE: "#6b7280", v.VAPOR: "#7c4d8a",
    v.PLAN: "#9aa1ab",
}

CSS = """
:root{--ink:#1c1f23;--sub:#5d646e;--line:#e3e0d8;--paper:#fbfaf6;--card:#ffffff}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
 font-family:system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
 line-height:1.65;font-size:15px}
.wrap{max-width:960px;margin:0 auto;padding:48px 28px 72px}
.kicker{font-size:12px;letter-spacing:.18em;color:var(--sub);text-transform:uppercase}
h1{font-size:30px;margin:6px 0 12px;font-weight:650;letter-spacing:-.01em}
h2{font-size:17px;margin:40px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
.meta{color:var(--sub);font-size:13px;display:flex;flex-wrap:wrap;gap:6px 18px}
.meta code{background:#f1eee6;padding:1px 5px;border-radius:3px;font-size:12px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:28px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px}
.kpi b{display:block;font-size:26px;font-weight:650;letter-spacing:-.02em}
.kpi span{font-size:12px;color:var(--sub)}
.grade{display:inline-block;margin-left:8px;font-size:12px;padding:1px 7px;border-radius:99px;
 border:1px solid var(--line);color:var(--sub);vertical-align:3px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;font-weight:600;color:var(--sub);font-size:12px;padding:6px 8px;
 border-bottom:1px solid var(--line)}
td{padding:9px 8px;border-bottom:1px solid #efece4;vertical-align:top}
td.id{color:var(--sub);font-variant-numeric:tabular-nums;white-space:nowrap}
.chip{display:inline-block;font-size:11px;padding:1px 7px;border-radius:99px;color:#fff;white-space:nowrap}
.ev{color:var(--sub);font-size:12px}
.fail{color:#b3352c;font-weight:600}
.todo li{margin:6px 0}
.todo .who{font-weight:600}
pre{background:#f3f0e8;border:1px solid var(--line);border-radius:6px;padding:10px 12px;
 font-size:12px;overflow-x:auto}
footer{margin-top:48px;padding-top:14px;border-top:1px solid var(--line);color:var(--sub);font-size:12px}
"""


def _e(text) -> str:
    return html.escape(str(text), quote=True)


def _bars(counts: dict, total: int) -> str:
    if total <= 0:
        return "<p class='ev'>无断言。</p>"
    rows = []
    for key in v.ALL:
        n = counts.get(key, 0)
        if not n:
            continue
        width = max(2, round(100.0 * n / total))
        rows.append(
            "<div style='display:flex;align-items:center;gap:10px;margin:5px 0;font-size:12px'>"
            "<span style='width:44px;color:var(--sub)'>%s</span>"
            "<span style='flex:1;background:#efece4;border-radius:3px;height:14px;overflow:hidden'>"
            "<span style='display:block;height:14px;width:%d%%;background:%s'></span></span>"
            "<span style='width:28px;text-align:right;font-variant-numeric:tabular-nums'>%d</span>"
            "</div>" % (_e(v.LABEL[key]), width, COLORS.get(key, "#888"), n)
        )
    return "".join(rows)


def render(claims: list, ctx: dict, conflicts=None, dups=None) -> str:
    m = metrics_mod.compute(claims, conflicts, dups)
    title = ctx.get("title", "project")
    rows = []
    for c in claims:
        ev = [e for e in c.evidence if e.get("kind") != "url" or e.get("ok") is None]
        ev_txt = " · ".join(
            "%s %s" % (e["pointer"], "OK" if e["ok"] else ("X" if e["ok"] is False else "?"))
            for e in ev[:3]
        ) or "—"
        rows.append(
            "<tr><td class='id'>%s</td>"
            "<td><span class='chip' style='background:%s'>%s</span></td>"
            "<td>%s</td><td class='ev'>%s</td></tr>" % (
                _e(c.id), COLORS.get(c.verdict, "#888"), _e(v.LABEL.get(c.verdict, c.verdict)),
                _e(c.text), _e(ev_txt))
        )

    todo = []
    for c in claims:
        if c.verdict in (v.CONTRADICTED, v.VAPOR, v.UNSUPPORTED):
            todo.append("<li><span class='who'>%s %s</span> %s<br><span class='ev'>%s</span></li>" % (
                _e(c.id), _e(v.LABEL[c.verdict]), _e(c.text), _e(c.note)))
    todo_html = "<ul class='todo'>%s</ul>" % "".join(todo) if todo else "<p class='ev'>没有需要改写的断言。</p>"
    conflict_html = ""
    if conflicts:
        items = []
        for g in conflicts:
            rows = "".join("<li>%s：%g —— %s</li>" % (_e(r["id"]), r["value"], _e(r["text"]))
                           for r in g["rows"])
            items.append("<li><b>%s</b> 出现 %d 个取值：%s<ul>%s</ul></li>" % (
                _e(g["fact"]), len(g["values"]),
                " / ".join("%g" % x for x in g["values"]), rows))
        conflict_html = "<h2>自相矛盾（同一件事，两个数）</h2><ul class='todo'>%s</ul>" % "".join(items)

    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>复盘取证报告 · {title}</title><style>{css}</style></head>
<body><div class="wrap">
<div class="kicker">retrolens · 复盘取证报告</div>
<h1>{title}<span class="grade">等级 {grade}</span></h1>
<div class="meta">
<span>项目 <code>{root}</code></span>
<span>{files} 个文件 / {loc} 行</span>
<span>复盘 <code>{aar}</code></span>
<span>生成 {ts}</span>
</div>

<div class="kpis">
<div class="kpi"><b>{cov}%</b><span>证据命中率（支持+部分 / 有锚点）</span></div>
<div class="kpi"><b>{bad}</b><span>矛盾（数字与实测冲突）</span></div>
<div class="kpi"><b>{vapor}</b><span>空话（只有形容词）</span></div>
<div class="kpi"><b>{anchor}%</b><span>锚点率（有锚点 / 陈述）</span></div>
</div>

<h2>判定分布</h2>
<div>{bars}</div>
<p class="ev">陈述 {stated} 条，计划 {plan} 条（计划是承诺，不计入分母）。
总体覆盖率 {overall}% · 空话率 {vapor_rate}% · 每条陈述平均 {density} 条可核证据</p>

<h2>逐条判定</h2>
<table><thead><tr><th>#</th><th>判定</th><th>断言</th><th>证据</th></tr></thead>
<tbody>{rows}</tbody></table>

<h2>需要改写的地方</h2>
{todo}
{conflicts}

<h2>复算</h2>
<pre>retrolens check {root_plain} --aar {aar_plain} --fail-under 60 --fail-on-contradiction</pre>
<footer>由 retrolens 生成 · 判定规则见 docs/rules.md · 每条结论都可用上面的命令重算</footer>
</div></body></html>
""".format(
        title=_e(title), css=CSS, grade=_e(m["grade"]), root=_e(ctx.get("root", "")),
        files=ctx.get("files", 0),
        loc=ctx.get("loc", 0), aar=_e(ctx.get("aar", "")), ts=_e(ctx.get("generated_at", "")),
        cov=m["evidence_rate"], bad=m["contradictions"], vapor=m["counts"].get(v.VAPOR, 0),
        density=m["evidence_density"], bars=_bars(m["counts"], m["claims"]),
        stated=m["stated"], plan=m["plan"], anchor=m["anchor_rate"],
        vapor_rate=m["vapor_rate"], overall=m["coverage_percent"], rows="".join(rows), todo=todo_html,
        conflicts=conflict_html,
        root_plain=_e(ctx.get("root", "")), aar_plain=_e(ctx.get("aar", "")),
    )
