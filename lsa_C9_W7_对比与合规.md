# C9 W7 产出 · 复盘对比、模板合规与 CI

> 姓名 lsa ｜ 提交 `7934ab6` ｜ 单元测试 94 个 ｜ 8 个文件 / +431 −5

## 本轮做出了什么

- `retrolens/diff.py`：两份 `check` 报告对比——指标差、判定变化、新增/删除断言
- `retrolens/profile.py`：AAR 模板合规（c9 / c8 / generic），检查必需章节与动力分 1–10
- `.github/workflows/ci.yml`：3 个操作系统 × 3 个 Python 版本
- `tools/pre-commit.sh`：提交前跑单测 + 自审
- `docs/rules.md`：把全部判定条件写成可手算的清单

## 关键设计：改写过的断言要能配对

如果只按文本哈希匹配，把"交付物共 9 个文件"改成"交付物共 5 个文件"，diff 会显示"删一条 + 加一条"——看不出**进化**。
所以加了相似度配对（`difflib.SequenceMatcher` ≥ 0.6），把它识别为"同一条的修订"：

```
$ retrolens diff old.json new.json

| 指标 | 之前 | 之后 | 变化 |
| 证据命中率 | 71.4% | 100.0% | +28.6 |
| 矛盾 | 1 | 0 | -1 |

## 判定变化
- `CONTRADICTED` → `SUPPORTED`：交付物共 5 个文件。
```

只把"判定真的变了"的列出来；措辞微调但判定不变的，不算变化。

## 模板合规

```
$ retrolens profile AAR.md --template c9
| 做了什么 | 有 |
| 哪些有效 | 有 |
| 哪些无效 | 有 |
| 动力检查 | 有 |
| 下周计划 | 有 |
- 动力分：7 / 10
- 结论：结构完整
```

C9 模板里"动力检查"最容易漏，而它恰恰是自驱项目最早亮红灯的地方——所以单独检查它、单独检查分数。

## 复算

```bash
git checkout 7934ab6
python -m unittest discover -s tests -t .     # 94 passed
python -m retrolens.cli profile examples/demo_AAR.md --template c9    # 缺 2 节，退出码 1
```
