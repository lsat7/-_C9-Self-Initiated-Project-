# C9 W4 产出 · 指标、等级与单文件 HTML 报告

> 姓名 lsa ｜ 提交 `46970b0` ｜ 单元测试 69 个 ｜ 4 个文件 / +316 −13

## 本轮做出了什么

- `retrolens/metrics.py`：覆盖率、锚点率、空话率、证据密度、等级
- `retrolens/render_html.py`：单文件 HTML 报告（内联 CSS + 手写 SVG 条形图，零外链零 JS）
- `retrolens/cli.py`：`check --html`，报告可双击打开、可直接发给别人
- 等级规则：**矛盾数封顶**——1 条矛盾最高 B，3 条最高 C，6 条直接 D

## 关键实现：为什么等级要封顶

第一版规则是"覆盖率 ≥85 就是 A"。演示语料里有一句"交付物共 9 个文件"（实测 5 个），覆盖率仍然能到 85%——**一个说假话的复盘拿了 A**。

改成两条约束：

1. 覆盖率定基础等级（≥85 A / ≥70 B / ≥50 C）
2. 矛盾数给上限（0 条才可能 A，1–2 条最高 B，3–5 条最高 C，≥6 条 D）

> 覆盖率衡量"有多少话可核"，矛盾衡量"有多少话是错的"，两者不能互相抵消。

## 报告长什么样

- 顶部四个数：覆盖率、矛盾、空话、证据密度
- 判定分布：手写 SVG 横条，不依赖图表库
- 逐条表：断言 / 判定（色块）/ 证据指针
- "需要改写的地方"：只列矛盾、空话、无证三类，按严重度排
- 底部一条可复算命令

排版用 Chrome 无头截图目检了两轮：第一版"计划"档色块太浅、证据列被截断，改了配色和截断长度。

## 真实输出

```
$ python -m retrolens.cli check examples/demo_project --aar examples/demo_AAR.md --html report.html
coverage  : 50.0%   grade: C   vapor: 1
report    : report.md
html      : report.html
```

## 复算

```bash
git checkout 46970b0
python -m unittest discover -s tests -t .     # 69 passed
python -m retrolens.cli check examples/demo_project --aar examples/demo_AAR.md --html report.html
```
