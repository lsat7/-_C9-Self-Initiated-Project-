# demo_project 第 2 轮复盘（演示语料）

## 做了什么

- MVP 交付了 `src/calc.py`，包含四则运算与百分比。
- 修复了除零崩溃，根因是没有捕获 `ZeroDivisionError`（见 `src/calc.py:18-21`）。
- 单元测试 7 个全部通过。
- 共提交 2 次，代码 35 行。
- 交付物共 9 个文件。
- 覆盖率提升到 92%。
- 已开源到 https://github.com/lsa/demo-project 。
- 把测试日志落在 `artifacts/test.log` 里，方便复核。
- 整体质量显著提升，协作非常顺畅。

## 哪些无效

- 第一版直接用 print 调试，浪费了半小时。

## 下周计划

- 接入 CI，把 `python -m unittest` 挂到 push 钩子上。
