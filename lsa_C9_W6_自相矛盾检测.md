# C9 W6 产出 · 自相矛盾检测

> 姓名 lsa ｜ 提交 `3d26956` ｜ 单元测试 85 个 ｜ 8 个文件 / +212 −22

## 本轮做出了什么

- `retrolens/contradiction.py`：同一事实出现两个取值 → 一组"自相矛盾"
- `contradiction.duplicates`：归一化后重复的断言（复制粘贴留下的）
- 空话词库从 20 条扩到 34 条（基本完成 / 大体上 / 效果不错 / 质量提升…）
- 报告新增"自相矛盾"与"重复断言"两个区块，章节号改为按出现顺序编号
- `cli check --fail-on-conflict`：有冲突时退出码 1

## 为什么这个功能值得单独做一周

单条断言核完，还有一个更隐蔽的问题：**同一份复盘里，同一件事被说了两个数**。

两条单看都能对上某个口径，放在一起才露馅。人读复盘是顺着读的，不会回头对账；机器会。

```
$ python -m retrolens.cli check examples/demo_project --aar conflict.md
evidence  : 50.0%（1/2 有锚点的断言核上了）  anchor: 66.7%  grade: N/A
verdicts  : SUPPORTED=1  CONTRADICTED=1  VAPOR=1
  [矛盾] C02 全部交付物一共 7 个文件
  [冲突] files.count 出现 2 个取值：5 / 7
gate      : FAIL (1 cross-claim conflict)
```

## 实现要点

- 只统计"**已绑定到事实**"的数字证据（`pointer` 里带 `(files.count)` 这类后缀），避免把"3 小时"和"3 个文件"凑成一对
- 计划类与例证类断言不参与冲突检测（前者是承诺，后者是引文）
- 报告里把每个取值的**原句**都列出来，让作者自己判断该信哪个——工具不猜

## 复算

```bash
git checkout 3d26956
python -m unittest discover -s tests -t .     # 85 passed
```

## 由来

这个功能不是设计出来的，是 W5 回归时顺手发现的：C4D 的复盘里"5 个文件"和"32 个文件"同时存在。
