# C9 W2 产出 · 证据核验与七档判定

> 姓名 lsa ｜ 提交 `d4c14a4` ｜ 单元测试 49 个 ｜ 8 个文件 / +713 −102

## 本轮做出了什么

- `retrolens/evidence.py`：五类证据核验——文件存在、行号区间、提交哈希、URL、数字
- `retrolens/verify.py`：七档判定（支持 / 部分 / 无证 / 矛盾 / 待核 / 空话 / 计划）
- `retrolens/facts.py`：把断言里的数字绑到可复算的事实（文件数、行数），无同口径时判"待核"
- `retrolens/render_md.py`：Markdown 取证报告（总览 + 逐条 + 待改清单）
- `retrolens/cli.py`：`check` 子命令 + 门禁退出码（`--fail-under` / `--fail-on-contradiction`）

## 关键实现：为什么是七档

二值判定会把"只有外链"和"文件不存在"混为一谈，前者是"我核不了"，后者是"你在瞎写"。混在一起的报告没法指导行动。

| 判定 | 触发 | 读者的动作 |
|---|---|---|
| 支持 | 所有可核锚点都成立 | 不用管 |
| 部分 | 有成立，但另有锚点只做到文件名匹配 | 补全路径 |
| 无证 | 引用了文件/目录但核不上 | 改引用或补文件 |
| 矛盾 | 数字与实测冲突 | 先改断言，不改事实 |
| 待核 | 只有外链 / 只有游离数字 | 人工确认 |
| 空话 | 有形容词、无数字、无锚点 | 删掉或补数字 |
| 计划 | 归属"下周计划" | 不计分（是承诺不是陈述） |

**弱证据必须降级**：只写 `calc.py` 不写 `src/calc.py`，就算命中也是"部分"——因为同名文件可能不止一个。

## 真实输出（演示语料，故意写坏）

```
$ python -m retrolens.cli check examples/demo_project --aar examples/demo_AAR.md
claims    : 10 stated / 1 plan
coverage  : 30.0%
verdicts  : SUPPORTED=3  UNSUPPORTED=3  CONTRADICTED=1  UNVERIFIABLE=2  VAPOR=1  PLAN=1
  [矛盾] C05 交付物共 9 个文件。
  [空话] C09 整体质量显著提升，协作非常顺畅。
gate      : FAIL (coverage 30.0% < 80.0%)

> 注：当时的指标还是"覆盖率"（后来在 W5 被推翻），所以这里显示 30.0% 而不是证据命中率。
```

## 复算

```bash
git checkout d4c14a4
python -m unittest discover -s tests -t .     # 49 passed
python -m retrolens.cli check examples/demo_project --aar examples/demo_AAR.md --md report.md
```

## 遗留

数字绑定还是"关键词优先级"的粗糙版本，一句话里混两种口径就会判错——这个账在 W5 才算清。
